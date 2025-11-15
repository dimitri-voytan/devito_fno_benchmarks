#!/bin/bash
#SBATCH -J tap_jupyter                # Job name #idv
#SBATCH -o tap_jupyter-%j.out # Name of stdout output file (%j expands to jobId)
#SBATCH -p gpu-a100    # Queue name
#SBATCH -N 1                    # Total number of nodes requested
#SBATCH -n 1                    # Total number of mpi tasks requested
#SBATCH -t 8:00:00                    # Run time (hh:mm:ss)
#SBATCH -A DMS21001
#SBATCH --mail-user 'dimitrivoytan@gmail.com' 
#SBATCH --mail-type 'ALL'

# conda activate my-env # for conda-synced venv
source ../../.venv/bin/activate # for uv-synced venv

# Loop through all .sh files in the current directory, excluding the current script
for run_id in {0..9} # number of repeats
do
    for script in tti.sh elastic.sh acoustic.sh vti_elastic.sh #elastic.sh tti.sh vti_elastic.sh
    do
        if [ -f "$script" ] && [ "$script" != "$(basename "$0")" ]; then
            echo "Running $script"
            bash "$script" "$run_id"
            echo "Finished $script"
            echo "-------------------"
        fi
    done
done

echo "All forward modeling scripts have been executed."