#!/bin/bash
export OMP_NUM_THREADS=1 CCX_NPROC_EQUATION_SOLVER=1 NOIMPACT=1
date > start.txt
"${CCX:-ccx_2.23_WSL}" single > run.log 2>&1
echo "exit=$?" > exit.txt
date >> exit.txt
