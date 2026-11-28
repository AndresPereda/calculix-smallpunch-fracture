# NOTICE

This repository contains **modifications to CalculiX 2.23** (CalculiX - A 3-dimensional finite element program,
Copyright (C) 1998-2025 Guido Dhondt), which is free software distributed under the **GNU General Public License, version 2**.
The modifications are published under the same license (see [`LICENSE`](LICENSE)).

The original CalculiX program is **not** included. Get it from <http://www.dhondt.de> (`ccx_2.23.src.tar.bz2`).
The modifications are distributed as patches ([`patches/`](patches)) and, for convenience, as the complete modified
files ([`src_modificados/`](src_modificados)); the patches are the reference. No compiled executables are distributed.
The original license headers of all files are unchanged.

## Notice of changes (GPL v2, section 2a)

The files below were changed with respect to CalculiX 2.23, by the owner of this repository (authorship: see the commit history).

**Fracture patch** (`patches/ccx-2.23-fracture.patch`, generated 18 October 2026):
`allocation.f`, `calcdamage.f`, `calinput.f`, `ccx_2.23.c`, `ccx_2.23step.c`, `checkconvergence.c`, `checkimpacts.f`,
`damageinitiations.f`, `extrapolate.f`, `frd.c`, `gencontelem_n2f.f`, `mechmodel.f`, `move.f`, `nonlingeo.c`,
`readnewmesh.c`, `restartread.f`, `results.c`, `skip.f`, `spooles.c`, plus the new file `system.h`.

**CFD study patch** (`patches/ccx-2.23-cfd-debug.patch`, generated 10 November 2026 from the working copy used in the CFD study):
`cfdconv.f`, `compdt.f`, `compfluidfem.c`, `con2phys.f`, `e_c3d_prhs.f`, `e_c3d_v1rhs.f`, `extrapolatefem.f`,
`gencontelem_f2f.f`, `initialcfdfem.f`, `mafillv1rhs.f`, `resultsp.f`, `resultsv1.f`, `updatecon.f`, `updatecontpen.f`.

What each change does is described in the [README](README.md).

No warranty: as in CalculiX itself, this software is distributed in the hope that it will be useful, but WITHOUT ANY
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
