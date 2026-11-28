# Small punch test of a GDL with CalculiX 2.23: fracture by element deletion

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24637705.svg)](https://doi.org/10.5281/zenodo.24637705)

Simulation of the *small punch* test (spherical punch on a thin fuel-cell GDL disc) with **CalculiX 2.23**,
using Rice-Tracey damage (`*DAMAGE INITIATION, CRITERION=RICETRACEY`) with **element deletion**, so that fracture is
simulated and the punch can go through the specimen.

![Punch force and fracture, axisymmetric model](results/force_and_fracture.png)

## Key Results

- The patched CalculiX 2.23 completes implicit dynamic simulations with damage-driven element deletion and contact, in the configurations documented here.
- The axisymmetric (2D) model reaches the full 3 mm of punch travel.
- The full 3D model (specimen + punch + two dies) also reaches the full 3 mm of punch travel (a single run with a single combination of settings).
- Fracture occurs in two regions, in both models:
  - a central hole beneath the punch,
  - a ring crack at the edge of the die opening.
- Peak force:
  - 2D: 18.1 N (coarse mesh) and 18.3 N (fine mesh),
  - 3D: 18.5 N.

> These are numerical results: the settings (artificial density, contact stiffness, damage limits) condition when and
> where the specimen breaks, and there is no comparison with experimental data. See [Limitations](#limitations).

## Main Contribution

The main contribution of this repository is a **CalculiX 2.23 patch** that lets damage-driven element deletion with
contact run to completion in implicit dynamics, for the configurations documented here. Run with CalculiX 2.23 without the
patch, the 2D example stopped at successive points in our tests: the input was not accepted; after a fix for that, the time
increment collapsed at first contact; and once the damage/deletion logic was added, the solver stopped with a singular matrix
after the first deleted element (details and logs in [`validation/stock_vs_patched/`](validation/stock_vs_patched)).
It is a numerical demonstration of *simulated fracture by element deletion*, not a validated fracture model.

## Repository Structure

| Folder / file | Content |
|---|---|
| [`patches/`](patches) | CalculiX source modifications: the fracture patch ([`ccx-2.23-fracture.patch`](patches/ccx-2.23-fracture.patch)) and an optional, independent CFD-study patch ([`ccx-2.23-cfd-debug.patch`](patches/ccx-2.23-cfd-debug.patch)) |
| [`src_modificados/`](src_modificados) | The complete modified CalculiX files, generated from the patches (for convenience; the patches are the reference) |
| [`build/`](build) | Makefile used to build the patched CalculiX on Linux / WSL |
| [`axisymmetric/`](axisymmetric) | 2D model generator and analysis tools |
| [`3d/`](3d) | 3D model input and tools |
| [`results/`](results) | 2D reference results |
| [`results-3d/`](results-3d) | 3D reference results and PrePoMax animation |
| [`validation/`](validation) | Verification tests, including [stock CalculiX vs. the patch](validation/stock_vs_patched) (what fails without each part of the patch) |
| [`docs/`](docs) | Additional documentation (full report, in Spanish) |
| [`NOTICE.md`](NOTICE.md), [`LICENSE`](LICENSE) | Notice of changes and license (GPL v2) |

## What the patch changes (summary)

| File | Change |
|---|---|
| `calcdamage.f` | Element deletion ordered by damage; environment variables `DELMAX` (max. elements deleted per increment) and `DDMAX` (max. damage increase per increment). |
| `mechmodel.f` | Damage softening with a minimum residual stiffness; environment variable `DAMCAP` (residual stiffness = 1 − DAMCAP before deletion; default 0.5). |
| `spooles.c`, `nonlingeo.c` | Degrees of freedom of nodes with no live element left are regularised (non-singular matrix) and **excluded from the convergence residual**. Without this, the residual of those nodes never goes down and the solver keeps cutting the increment until it dies. |
| `gencontelem_n2f.f` | "Dead" slave nodes do not generate contact. |
| `checkconvergence.c` | `NOIMPACT=1` disables the impact-energy rule, which reduced the increment to 1e-11 when contact started. |
| `checkimpacts.f` | More tolerant energy thresholds. |
| `calinput.f`, `damageinitiations.f` | Fix for the reading of `*DAMAGE INITIATION`. |
| `allocation.f`, `extrapolate.f` | Fixes for a memory error (SIGSEGV) with contact + damage. |
| `skip.f`, `restartread.f` | Fix for restart reading/writing (damage block). |
| `move.f`, `ccx_2.23.c`, `ccx_2.23step.c`, `readnewmesh.c`, `results.c`, `system.h`, `frd.c` | **Not fracture-related**: minimum fixes to compile on Linux/WSL with gfortran/gcc. `move.f` imports Intel's `ifport` in the original (disabled); the Windows-only `_set_output_format` call is commented out in `ccx_2.23.c` / `ccx_2.23step.c`; `readnewmesh.c` returns `NULL` from a `void` function (fixed); `system.h` (a small portability header, only active on non-Linux systems) is included from `results.c`; `frd.c` and the two `ccx_2.23*.c` files also carry the compile-date string. |

In total the patch touches 20 files. It contains quite a few `DBG_*` messages in the fracture code that make the log very long.
The complete modified files are in [`src_modificados/fracture/`](src_modificados/fracture).

## Requirements and build (Ubuntu / WSL)

```bash
sudo apt install build-essential gfortran libspooles-dev libarpack2-dev liblapack-dev libblas-dev python3 python3-matplotlib
```

1. Download the CalculiX 2.23 source (`ccx_2.23.src.tar.bz2`, <http://www.dhondt.de>) and unpack it.
2. Apply the patch from the `CalculiX/ccx_2.23` folder:

   ```bash
   cd CalculiX/ccx_2.23
   patch -p1 < /path/to/this/repo/patches/ccx-2.23-fracture.patch
   ```
3. Build (`Makefile_WSL` is in [`build/`](build/Makefile_WSL); copy it into `src/`):

   ```bash
   cp /path/to/this/repo/build/Makefile_WSL src/
   cd src && touch date.pl && chmod +x date.pl
   make -f Makefile_WSL
   ```
   This produces `ccx_2.23_WSL`.

**What was verified.** The patch applies cleanly to the original 2.23 source (20 patched files, no rejects) and builds
with the Makefile in `build/`. A coarse-mesh 2D run made with that build (original source + this patch) was compared with the
reference [`results/coarse_dr0.05_nz8/force_vs_displacement.csv`](results/coarse_dr0.05_nz8/force_vs_displacement.csv):
the force differs by 0.00 N at all 95 points up to 2.6 mm of travel, including the peak (18.07 N at 2.19 mm). Between 2.6 and
2.95 mm, inside the post-fracture cascade, the difference reaches 0.39 N (2 % of the peak); the test run was stopped at
2.95 mm of the 3 mm because its increments had become tiny, so that last part was not compared further.
The optional CFD patch also applies cleanly on top of this one (14 more files, no overlap, no rejects) and the result builds.

## Using the axisymmetric model (2D, about one hour)

All commands are run from the **repository root**. Generate the `.inp` and run it (example = coarse mesh of
[`results/coarse_dr0.05_nz8/`](results/coarse_dr0.05_nz8)):

```bash
export CCX=/path/to/ccx_2.23_WSL
mkdir -p runs/axi-demo && python3 axisymmetric/axi2d.py runs/axi-demo/axi.inp \
    cstiff=100 ig=9 full=1 dens_gdl=1.9e-5 dr=0.05 nz=8
cd runs/axi-demo
export OMP_NUM_THREADS=1 CCX_NPROC_EQUATION_SOLVER=1
NOIMPACT=1 DAMCAP=0.995 DDMAX=0.01 DELMAX=1 $CCX axi > run.log
cd ../..          # back to the repository root
```

The coarse mesh takes about one hour; the fine one several hours. [`axisymmetric/run_example.sh`](axisymmetric/run_example.sh) does the same in one command.
Note `dens_gdl=1.9e-5` t/mm³: the GDL density is multiplied by **10⁴** in this example (the real value is 1.9e-9), see [Limitations](#limitations).

Analysis (from the repository root; `demo` is the run name, i.e. the folder `runs/axi-demo`):

```bash
python3 axisymmetric/analysis/axi_analyze.py demo   # force vs travel, deleted elements, CSVs
python3 axisymmetric/analysis/axi_map.py demo       # map of deleted elements by layer
```

`axi2d.py` options (`key=value`): `dr`, `nz`, `rfine`, `hmax`, `grow` (mesh), `thick`, `gap`, `R`, `stroke`, `period`
(step time), `cstiff` (contact stiffness), `dens_gdl`, `egdl` (GDL modulus), `full` (1 = fully integrated `CAX8`
elements, 0 = `CAX8R`), `ig` (IG parameter of `*CONTROLS`), `hht`, `alpha`, `beta`, `slaveface`, `static2`,
`face` (master face of the punch; **2** is the right one: in 2D elements `S1…S4` are the sides 1-2, 2-3, 3-4, 4-1).

## Results (axisymmetric model)

| Mesh | Peak force | Travel at peak | Deleted elements* |
|---|---|---|---|
| coarse (0.05 mm × 8 layers) | 18.1 N | 2.19 mm | ≈ 137 |
| fine (0.03 mm × 12 layers) | 18.3 N | 2.16 mm | ≈ 333 |

\* Counted from the log; it may include an element deleted in an increment attempt that was later rolled back.

Two fracture zones, the same in both meshes: (1) a central hole through the whole thickness (it starts on the
lower face, under the punch), and (2) an annular crack on the upper face at the edge of the die opening
(r ≈ 1.8–1.9 mm) that goes down almost the whole thickness.

## 3D model (run `v3d-b`)

![3D vs 2D](results-3d/force_and_fracture_3d.png)

`C3D10` tetrahedral mesh: 8197 elements in the specimen, plus deformable punch and upper and lower dies
(54 512 elements in total, 100 370 nodes), node-to-surface contact. Same geometry and travel as the 2D model; same
material, but the GDL density is multiplied by **10³** here (1.9e-6 t/mm³) instead of 10⁴ as in the 2D example.
Run of about 14 hours (50 700 s of CPU, 1499 increments, a single core).

Settings of the run that finished: `NOIMPACT=1 DAMCAP=0.995 DDMAX=0.01 DELMAX=1`, `*CONTROLS` with IG=9,
GDL density 1.9e-6 t/mm³ (the real one is 1.9e-9: ×1000), contact stiffness 100, `*DAMPING ALPHA=0.05, BETA=0`,
step period 0.1 and maximum increment 0.00047 (see [`3d/single_v3d-b.inp.gz`](3d/single_v3d-b.inp.gz)).

- **Force:** peak of 18.5 N, with the punch at 2.19 mm of total travel (1.21 mm after first contact); at the end ≈ 0.2 N (the punch has already gone through). The curve agrees with the 2D one within a few %, although the two use different density factors (10³ and 10⁴).
- **Fracture:** 1092 elements deleted out of the 8197 of the specimen, in two zones, as in the 2D model:
  1. central hole (r < 1.5 mm, 502 elements), which starts on the lower face under the punch (first element at 87.0 % of the travel);
  2. ring at the edge of the die opening (r ≈ 1.5–2.0 mm, 590 elements), which starts at 89.4 %.
- Data sheet: [`results-3d/v3d-b/`](results-3d/v3d-b) (force, deleted elements with their position, analysis, log).

**Three other 3D runs with the same mesh died** (minimum-increment error) with other settings:
density ×10⁴ with `DELMAX=1` (358 elements deleted, 98.5 % of the travel), density ×10⁴ with `DELMAX=4`
(332 elements, 92 %) and `DELMAX=15` (661 elements, 90 %). Since the density also differs between the run that
finished (×10³) and the first of the ones that died (×10⁴), the effect of each setting cannot be separated, and it is not known
whether the run that finished is robust or specific to that particular combination of settings.

To repeat it (about 14 hours, with the patched CalculiX; from the repository root):

```bash
mkdir -p runs/v3d && gunzip -c 3d/single_v3d-b.inp.gz > runs/v3d/single.inp && cd runs/v3d
export OMP_NUM_THREADS=1 CCX_NPROC_EQUATION_SOLVER=1
NOIMPACT=1 DAMCAP=0.995 DDMAX=0.01 DELMAX=1 /path/to/ccx_2.23_WSL single > run.log
```

### Viewing the 3D result in PrePoMax

[`results-3d/prepomax_animation/`](results-3d/prepomax_animation):

- [`animation.frd.zip`](results-3d/prepomax_animation/animation.frd.zip) (35 MB; unzip it to get the 192 MB `animation.frd`, too big for GitHub uncompressed): **a single file** with 34 time instants (specimen + punch, no dies) to replay the motion.
  The mesh is the initial one; at each instant, results are written only for the nodes that still belong to a live
  element, as CalculiX does. PrePoMax does not draw elements that lack nodal results, so deleted elements disappear.
- `frame_t….frd`: seven single instants after the fracture, with the deleted elements removed from the mesh.
- They are generated with [`3d/tools/frd_anim.py`](3d/tools/frd_anim.py) (the full `.frd` of the run is 53 GB and cannot be opened directly).
- Checked in **PrePoMax 2.5.0**: `animation.frd` opens with `File → Open`, can be replayed instant by instant, and the
  deleted elements disappear. Some loose fragments of the specimen remain visible around the punch.
- An element that was deleted may still be drawn if all its nodes are shared with live elements.
- On Windows 11, **Smart App Control** can prevent PrePoMax from starting (it blocks unsigned programs); it has nothing to do with these files.

## Geometry and material

Specimen of 3 mm radius and 0.46 mm thickness, clamped in a ring (r ≥ 1.95 mm); spherical punch of R = 1.19 mm
with an initial gap of 0.9584 mm. Units: mm, N, MPa, t/mm³.

GDL: E = 100 MPa, ν = 0.3, plasticity with hardening (10 MPa → 30 MPa), Rice-Tracey with (0.30; 1.0).
Punch: steel, E = 193 GPa, displacement-controlled.

## Important things I found out (they can save a lot of time)

- **The `FORC` force in the `.frd` of an axisymmetric model is already that of the full revolution.** The `.dat`
  (`*NODE PRINT`) gives the 2° sector (÷180). See [`validation/flat_test.py`](validation/flat_test.py) and [`validation/flat_frd.py`](validation/flat_frd.py).
- In the `.frd` of an axisymmetric model only the nodes of the mid-plane are written.
- Reduced-integration elements (`CAX8R`) become unstable when neighbouring elements are deleted (hourglass modes);
  fully integrated ones (`CAX8`) withstand the cascade.
- Nodes and elements must be numbered compactly: CalculiX allocates memory according to the highest label.
- `*DAMPING` must go before the steps if `*RESTART` is used.

## Limitations

- The numerical settings determine **when and where** it breaks. They are **not material properties**: step period
  compressed 10×, contact stiffness 100, `DAMCAP`/`DDMAX`/`DELMAX`, and an artificial **GDL density** (inertial
  stabilisation) multiplied by **10⁴ in the 2D example** (`dens_gdl=1.9e-5`) and by **10³ in the 3D run that finished**
  (1.9e-6); the real density is 1.9e-9 t/mm³. The material properties themselves are the ones in "Geometry and material".
  The kinetic energy is still very small compared with the strain energy, but no full sensitivity study has been done.
- The 3D result is a single run; three other 3D runs with other settings died.
- Only cracks with rotational symmetry (in the 2D model).
- A too small `DDMAX` artificially limits the damage (with `DDMAX=0.005` the specimen did not break).
- Not compared against experimental data.

## Second patch (optional): CFD thermodynamic study

[`patches/ccx-2.23-cfd-debug.patch`](patches/ccx-2.23-cfd-debug.patch) comes from the earlier part of this project: a study of the **compressible CFD solver
of CalculiX 2.23** (RAE2822 airfoil, `*CFD,FEM,COMPRESSIBLE`, SST turbulence, no-slip adiabatic wall), in which the density
suddenly became negative (the run ended with `*ERROR in compdt; negative time increment`) and the energy looked inflated.
The patch is the instrumentation used to find out why. It is **not needed for fracture** and touches 14 files that the
fracture patch does not touch, so the two patches can be applied independently or together.
The study concluded that the density failure came from the combination of a viscous no-slip wall with the resolution of the old
mesh (not from a bug in the solver): the new mesh removed it. The full study is in
[`docs/Informe_completo_small_punch_CalculiX.pdf`](docs/Informe_completo_small_punch_CalculiX.pdf) (in Spanish; chapter 2 and appendix D).
The complete modified files are in [`src_modificados/cfd-debug/`](src_modificados/cfd-debug).

| File(s) | Change |
|---|---|
| `updatecon.f`, `resultsp.f`, `resultsv1.f`, `compdt.f`, `compfluidfem.c`, `e_c3d_v1rhs.f`, `e_c3d_prhs.f`, `mafillv1rhs.f`, `initialcfdfem.f`, `cfdconv.f`, `con2phys.f`, `updatecontpen.f` | **Diagnostics only** (`DBG_*` prints; no change in results): density, energy and time step of selected nodes (e.g. `DBG RHO CROSS ZERO` when the density update crosses zero), energy-balance and continuity splits per element, convergence norms, minimum-time-step node. They write a lot to the log and refer to node/element numbers of the RAE2822 mesh. |
| `extrapolatefem.f` | **Fix**: the orientation array `ielorien` is no longer read when the element has no orientation (the original reads it in the same `if` as the test, which is out of bounds). Same kind of fix as `extrapolate.f` in the fracture patch, here for the CFD version. |
| `gencontelem_f2f.f` | **Workarounds** for face-to-face contact in dynamics (`nmethod=4`): the static-only initial-gap ramp is dropped and contact is detected with a small positive clearance (0.05) instead of requiring real interpenetration; plus `DBG_MINCLEAR` diagnostics. The fracture models use node-to-surface contact (`gencontelem_n2f.f`), so they do not use this. |

Apply it the same way as the other one, from `CalculiX/ccx_2.23`:

```bash
patch -p1 < /path/to/this/repo/patches/ccx-2.23-cfd-debug.patch
```

## Additional documentation

[`docs/Informe_completo_small_punch_CalculiX.pdf`](docs/Informe_completo_small_punch_CalculiX.pdf): full report of the study (in Spanish).

## How to cite

> Pereda, A. (2026). *Small punch test of a GDL with CalculiX 2.23: fracture by element deletion* (v1.0.0). Zenodo.
> <https://doi.org/10.5281/zenodo.24637741>

`10.5281/zenodo.24637741` identifies version 1.0.0; [`10.5281/zenodo.24637705`](https://doi.org/10.5281/zenodo.24637705)
always points to the latest version. Machine-readable metadata: [`CITATION.cff`](CITATION.cff).

## License

CalculiX is free software under **GPL v2**; the patches, the modified files and this repository are published under the same
license ([`LICENSE`](LICENSE)). The original CalculiX program and compiled executables are not distributed here; see
[`NOTICE.md`](NOTICE.md) for the notice of changes.
