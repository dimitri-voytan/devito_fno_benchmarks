# FNO vs Devito Computational Cost Comparison

This repository contains benchmarking scripts and tools for comparing the computational cost of Fourier Neural Operators (FNO) to Devito, a domain-specific language for finite difference methods.

## Table of Contents

1. [Installation](#installation)
   - [nvhpc](#nvhpc-installation)
   - [Using uv pip (recommended)](#using-uv-and-pip)
   - [Using Conda](#using-conda)
2. [Usage](#usage)
3. [Directory Structure](#directory-structure)
4. [Contributing](#contributing)
5. [License](#license)

## Installation

Choose one of the following methods to set up your environment:

> **⚠️ Warning:** These experiments were conducted on NVIDIA A100 GPUs and require at least 40GB of VRAM to run. 

### NVHPC

NVHPC is used to run devito simulations on GPU. To download, follow the instructions at:

https://developer.nvidia.com/hpc-sdk-downloads

### Package

### Using uv and pip

0. Install uv
   see https://docs.astral.sh/uv/getting-started/installation/#installation-methods
   ```
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```


1. Clone this repository:
   ```
   git clone https://github.com/dimitri-voytan/devito_fno_benchmarks.git
   cd devito_fno_benchmarks
   ```

2. Create a virtual environment:
   ```
   uv sync
   source .venv/bin/activate
   ```

3. Install the package and its dependencies:
   ```
   pip install -e .
   ```

4. To run jupyter notebooks, create a server (Optional)
```
uv run --with jupyter jupyter lab
```
Jupyter lab will start the server at http://localhost:8888/lab. You will need to copy and paste the provided access URL
e.g. http://localhost:8888/lab?token=MY_TOKEN

### Using Conda

1. Clone this repository:
   ```
   git clone https://github.com/dimitri-voytan/devito_fno_benchmarks.git
   cd devito_fno_benchmarks
   ```

2. Ensure you have Anaconda installed. If not, download it from the official Anaconda website: https://www.anaconda.com/products/distribution and follow the instructions to install.
   To verify your Anaconda installation, run:
   ```
   conda --version
   ```

3. Create a Conda environment:
   ```
   conda create -n fno-devito python=3.11
   conda activate fno-devito
   ```

4. Install the package and its dependencies:
   ```
   uv pip install -e .
   ```

## Usage

Profiling scripts for Devito are available in the `scripts/devito` directory. To run a benchmark:
> **⚠️ Warning:** All scripts will take a long time to run (up to 48 hours) 

1. Navigate to the directory:
   ```
   cd scripts/devito
   ```

2. To run all the devito benchmarks
   ```
   sh submit.slurm # on slurm systems submit to the job queue with sbatch
   ```

3. Or you can run individual benchmarks e.g.
   ```
   sh ./acoustic.sh
   ```
For detailed information on each script and its parameters, refer to the comments within the script files.

Profiling Scripts for FNO are available in the `scripts/fno` directory: To run:

1. Navigate to the directory:
   ```
   cd scripts/fno
   ```

2. Run all benchmarks
   ```
   sh run_all.sh
   ```

3. Or you can run a specific configuration
   ```
   python run_fno_profiling.py \
   --hidden_channels "$hidden_channel" \
   --layers "$layer" \
   --rank "$rank" \
   --modes "$mode"
   ```

## Plotting

The figures from the text can be reproduced by running the notebook in `devito_fno_benchmarks/plotting`

## Directory Structure

- `scripts/`: Contains profiling and benchmarking scripts
- `devito_fno_benchmarks/`: Source code for the Devito implementations
  - `vti_elastic/`: Vertical Transverse Isotropic (VTI) elastic wave equation implementation
  - `plotting/`: Plotting utilities


