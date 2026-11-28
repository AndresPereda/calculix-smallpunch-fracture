#!/bin/bash
mkdir -p "${WORK_DIR:-work}/axicalib" && cd "${WORK_DIR:-work}/axicalib"
cat > c.inp <<'EOF'
*NODE
1, 0., 0., 0.
2, 1., 0., 0.
3, 1., 1., 0.
4, 0., 1., 0.
5, 0.5, 0., 0.
6, 1., 0.5, 0.
7, 0.5, 1., 0.
8, 0., 0.5, 0.
*ELEMENT, TYPE=CAX8R, ELSET=E1
1, 1,2,3,4,5,6,7,8
*NSET, NSET=BOT
1,2,5
*NSET, NSET=TOP
3,4,7
*NSET, NSET=AX
1,4,8
*MATERIAL, NAME=M
*ELASTIC
1000., 0.
*SOLID SECTION, ELSET=E1, MATERIAL=M
*STEP
*STATIC
*BOUNDARY
AX,1,1,0
BOT,2,2,0
TOP,2,2,0.01
*NODE PRINT, NSET=TOP, TOTALS=ONLY
RF
*END STEP
EOF
cp "${CCX:-ccx_2.23_WSL}" .
./ccx_2.23_WSL c > c.log 2>&1
cat c.dat
echo "expected full revolution F = E*A*eps = 1000*pi*0.01 = 31.416"
