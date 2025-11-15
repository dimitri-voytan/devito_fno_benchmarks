#!/bin/bash
#SBATCH -J run_fno_profiling                # Job name #idv
#SBATCH -o run_fno_profiling-%j.out # Name of stdout output file (%j expands to jobId)
#SBATCH -p gpu-a100    # Queue name
#SBATCH -N 1                    # Total number of nodes requested
#SBATCH -n 1                    # Total number of mpi tasks requested
#SBATCH -t 48:00:00                    # Run time (hh:mm:ss)
#SBATCH -A DMS21001
#SBATCH --mail-user 'dimitrivoytan@gmail.com' 
#SBATCH --mail-type 'ALL'

export PYTHONFAULTHANDLER=1

# conda activate my-env # for conda-synced venv

DFNO_BENCHMARKS_ROOT="$(python -c 'import pathlib, devito_fno_benchmarks as m; print(pathlib.Path(m.__file__).resolve().parents[1])')"

if [ ! -d "$DFNO_BENCHMARKS_ROOT" ]; then
    echo "Error: DFNO_BENCHMARKS_ROOT does not exist"
    echo "uv pip install -e the repository to the current environment"
    exit 1
fi

source $DFNO_BENCHMARKS_ROOT/../.venv/bin/activate # for uv-synced venv

# Define parameters
hidden_channels=(12 24 36)
layers=(4 8 12)
ranks=(0.25 0.5 0.75)
modes=(8 16 32)

# Loop through all combinations
for hidden_channel in "${hidden_channels[@]}"; do
    for layer in "${layers[@]}"; do
        for rank in "${ranks[@]}"; do
            for mode in "${modes[@]}"; do
                echo "Running: hidden_channels=$hidden_channel, layers=$layer, rank=$rank, mode=$mode"
                
                python run_fno_profiling.py \
                    --hidden_channels "$hidden_channel" \
                    --layers "$layer" \
                    --rank "$rank" \
                    --modes "$mode"
                
                    # Add a small delay between runs

                sleep 1
            done
        done
    done
done

echo "All experiments completed."