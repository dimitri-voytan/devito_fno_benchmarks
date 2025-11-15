# FOR GPU RUNS
# Attempt to load the NVHPC module
if ml use /scratch/projects/compilers/nvhpc_23.7/modulefiles && ml nvhpc; then
    echo "Successfully loaded NVHPC module."
else
    echo "Failed to load NVHPC module. This might not be available on all systems."
    echo "Continuing with default environment..."
fi

# Get the path to the devito_fno_benchmarks package
DEVITO_FNO_BENCHMARKS_PATH=$(python -c "import devito_fno_benchmarks; import os; print(os.path.dirname(devito_fno_benchmarks.__file__))")

export DEVITO_PLATFORM="nvidiaX"
export DEVITO_LANGUAGE="openacc"
export DEVITO_ARCH="nvc"
export DEVITO_OPT="advanced" 
export DEVITO_LOGGING="DEBUG"
export DEVITO_AUTOTUNING="max"

#Clear devito cache
echo "Clearing Devito Cache"
rm -r /tmp/devito-*
run_id=${1:-0} # default run id 0 if not provided

shape_values=($(seq 128 $(( (512 - 128) / 7 )) 512))

coarse_value() {
  echo "$1 / 2.5" | bc
}


# Run a fine grid dimulation
for value in "${shape_values[@]}"
do
  tn=$(python -c "print(int(1000 * $value * (1/60)))")
  python $DEVITO_FNO_BENCHMARKS_PATH/devito_benchmark.py run -r $run_id -P vti_elastic -d "$value" "$value" "$value" -s 10 10 10 -so 12 --tn "$tn" -op forward --dump-summary True --warmup
  mv performance_summary-vti_elastic-forward-shape-$value-$value-$value performance_summary-vti_elastic-forward-shape-$value-$value-$value-$run-${tn}
done

# Run a coarser grid simulation
for value in "${shape_values[@]}"
do
  coarse=$(coarse_value "$value")
  tn=$(python -c "print(int(1000 * $value * (1/60)))")
  python $DEVITO_FNO_BENCHMARKS_PATH/devito_benchmark.py run -r $run_id -P vti_elastic -d "$coarse" "$coarse" "$value" -s 25 25 10 -so 12 --tn "$tn" -op forward --dump-summary True --warmup
  mv performance_summary-vti_elastic-forward-shape-$coarse-$coarse-$value performance_summary-vti_elastic-forward-shape-$coarse-$coarse-$value-$run-${tn}
done