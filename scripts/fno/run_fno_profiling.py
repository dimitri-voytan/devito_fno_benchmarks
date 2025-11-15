# This script is used to profile the runtime of the FNO model.
# The results are saved to a CSV in batches,
# one for each combination of hidden channels, layers, modes, and rank to avoid memory issues with long-running programs.
import argparse
import gc
import os
from datetime import datetime
from time import perf_counter_ns

import numpy as np
import pandas as pd
import torch.jit
from neuralop.models import TFNO3d
from scipy import stats

torch.manual_seed(0)
torch.cuda.manual_seed_all(0)
torch.backends.cudnn.deterministic = True

# Wave modes
# --------------------------------

# acoustic
# vp -> p (1 channel) Ignoring density
# elastic
# vp, vs, rho  -> u_x, u_y, u_z (3 channels) OR (6 channels) tau_x, tau_y, tau_z, v_x, v_y, v_z
# tti_acoustic
# vp, episilon, delta, theta, phi ->  p (1 channel) Equation is solved in u/v (each has 3 components) but we assume we can take trace of stress to get pressure for FNO
# vti_elastic
# vp_v, vs_v, rho, epsilon, eta, delta, theta -> u_x, u_y, u_z (3 channels) OR  tau_x, tau_y, tau_z, v_x, v_y, v_z (6 channels)

# Input and output channels don't really make a difference in cost
input_channels = dict(acoustic=1, elastic=3, tti_acoustic=5, vti_elastic=5)
output_channels = dict(acoustic=1, elastic=3, tti_acoustic=1, vti_elastic=3)

wave_modes = ["acoustic", "elastic", "tti_acoustic", "vti_elastic"]

# GPU memory limit for A100 40GB allows up to 256**3, depending on the parameterization,
# If memory is exceeded, we will catch errors and continue
MAX_SIZE = 256

grid_spacings = [
    (10, 10, 10),
    (25, 25, 10),
    # In the paper we present results for (25, 25, 25) as well, but it's redundant computationally with the (10, 10, 10) case,
    # as we can multiply the dx==dy==dz==10 case by 2.5 to get the physical extension of the second case
]


def get_input_sizes(
    dx: int, dy: int, dz: int, max_size: int = MAX_SIZE, num_sizes: int = 7
) -> list[tuple[int, int, int]]:
    step = (max_size - 64) // num_sizes
    if dx == dy == dz == 10:
        return [(n, n, n) for n in range(64, max_size + 1, step)]
    # The case dx==dy==dz==25 is redundant with the case dx==dy==dz==10, so we skip it
    # This is because we can multiply the dx==dy==dz==10 case by 2.5 to get the physical extension of the second case
    elif dx == dy == 25 and dz == 10:
        return [
            (coarse_value(n), coarse_value(n), n) for n in range(64, max_size + 1, step)
        ]
    else:
        raise ValueError(f"Invalid grid spacing: {dx}, {dy}, {dz}")


def coarse_value(value):
    return int(value // 2.5)


def parse_args():
    parser = argparse.ArgumentParser(description="FNO GPU Benchmark")
    parser.add_argument("--hidden_channels", type=int, required=True)
    parser.add_argument("--layers", type=int, required=True)
    parser.add_argument("--rank", type=float, required=True)
    parser.add_argument("--modes", type=int, required=True)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    n_modes_height = n_modes_width = n_modes_depth = args.modes

    results = []

    for wave_mode in wave_modes:
        in_channels = input_channels[wave_mode]
        out_channels = output_channels[wave_mode]

        for spacing in grid_spacings:
            dx, dy, dz = spacing
            input_sizes = get_input_sizes(dx, dy, dz)
            for nx, ny, nz in input_sizes:
                # Create the model
                try:
                    model = (
                        TFNO3d(
                            n_modes_height,
                            n_modes_width,
                            n_modes_depth,
                            args.hidden_channels,
                            in_channels=in_channels,
                            out_channels=out_channels,
                            n_layers=args.layers,
                            joint_factorization=True,
                            rank=args.rank,
                        )
                        .cuda()
                        .eval()
                    )

                    # Compile with a sample input
                    sample_input = torch.randn((1, in_channels, nx, ny, nz)).cuda()

                    with torch.inference_mode():
                        traced_module = torch.jit.trace(
                            model, sample_input, check_trace=False
                        )
                        optimized_traced_module = torch.jit.optimize_for_inference(
                            traced_module
                        )

                    # Do 5 dry runs to ensure compiled has done all the optimizations
                    for _ in range(5):
                        with torch.inference_mode():
                            optimized_traced_module(sample_input)

                    elapsed = []

                    # synchronize ensures that perf_counter_ns waits for cuda computations to finish
                    with torch.inference_mode():
                        for _ in range(100):
                            torch.cuda.synchronize()
                            tic = perf_counter_ns()
                            optimized_traced_module(sample_input)
                            torch.cuda.synchronize()
                            dt = (perf_counter_ns() - tic) / 1e9
                            elapsed.append(dt)

                    # record performance
                    mean_time = np.mean(elapsed)
                    std_time = np.std(elapsed, ddof=1)
                    sem = std_time / np.sqrt(len(elapsed))
                    ci_95 = list(
                        stats.t.interval(
                            0.95, len(elapsed) - 1, loc=mean_time, scale=sem
                        )
                    )

                    results.append(
                        {
                            "wave_mode": wave_mode,
                            "nx": nx,
                            "ny": ny,
                            "nz": nz,
                            "dx": dx,
                            "dy": dy,
                            "dz": dz,
                            "mean_time": mean_time,
                            "std_time": std_time,
                            "ci_95": ci_95,
                            # This assumes that the we are at nyquist sample rate for 30 Hz (1/2 * 60 per second)
                            "time_for_1_2_sec": mean_time * 30,
                            "hidden_channels": args.hidden_channels,
                            "n_modes": args.modes,
                            "layers": args.layers,
                            "rank": args.rank,
                        }
                    )
                except Exception as e:
                    # Skip if out of memory
                    if "memory" in str(e):
                        continue
                    else:
                        raise e

                # Clear memory
                del model, sample_input, traced_module, optimized_traced_module
                torch.cuda.empty_cache()
                gc.collect()

    # Convert results to DataFrame
    results_df = pd.DataFrame(results)

    # Create results directory if it doesn't exist
    os.makedirs("./results", exist_ok=True)

    # Generate unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"fno_experiment_results_hidden_channels_{args.hidden_channels}_layers_{args.layers}_rank_{args.rank}_{timestamp}_modes_{args.modes}.csv"

    # Save results to CSV. Use many small files (across runs) in case memory issues crash a monolithic run
    results_df.to_csv(f"./results/{filename}", index=False)

    print(f"Results saved to ./results/{filename}")
