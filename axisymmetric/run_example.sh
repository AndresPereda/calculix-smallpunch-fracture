#!/bin/bash
# Runs the coarse axisymmetric example (about one hour). Usage: CCX=/path/to/ccx_2.23_WSL bash axisymmetric/run_example.sh [name]
# Must be launched from the repository root.
set -e
name=${1:-demo}
: "${CCX:?set CCX to the patched ccx_2.23_WSL executable}"
CCX=$(readlink -f "$CCX")
mkdir -p runs/axi-$name
python3 axisymmetric/axi2d.py runs/axi-$name/axi.inp cstiff=100 ig=9 full=1 dens_gdl=1.9e-5 dr=0.05 nz=8
cd runs/axi-$name
export OMP_NUM_THREADS=1 CCX_NPROC_EQUATION_SOLVER=1
NOIMPACT=1 DAMCAP=0.995 DDMAX=0.01 DELMAX=1 "$CCX" axi > run.log 2>&1
echo "finished; now run: RUNS_DIR=runs python3 axisymmetric/analysis/axi_analyze.py $name"
