# Small punch fracture with CalculiX 2.23: damage and element deletion

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24637705.svg)](https://doi.org/10.5281/zenodo.24637705)

Fixes to **CalculiX 2.23** for ductile damage with element deletion (`*DAMAGE INITIATION, CRITERION=RICETRACEY`),
a comparison with **published small punch tests on P91 steel**, and a numerical study of a fuel-cell GDL disc
(not compared with experiments).

![P91 small punch: experiment and model, six thicknesses](validation/p91_small_punch/p91_six_thicknesses.png)

## Corrections to version 1.0.0

Version 1.1.0 supersedes the fracture results of 1.0.0. What was wrong:

1. **Reading of `*DAMAGE INITIATION`.** Stock 2.23 does not register it as a material keyword (`readinput.c`), so the
   damage data goes to whatever comes last in the material list. The 1.0.0 workaround only worked when the damaged
   material was the second one. The 1.0.0 statement that without its damage changes the specimen does not break was
   wrong: the damage never reached the material.
2. **Stress triaxiality.** With `NLGEOM`, stock 2.23 computes damage from the second Piola-Kirchhoff stress instead of
   the true (Cauchy) stress. All 1.0.0 fracture curves used it. Fixed by patch 4.
3. **The 18 N peak depended on numerical limits.** With `DDMAX` (maximum damage per increment), halving the time
   increment changed the 2D peak from 18.07 N to 14.11 N. `DDMAX`, `DAMCAP` and `DELMAX` are no longer used.
4. **CFD study.** 1.0.0 concluded that the density failure came from the old mesh and that the new mesh removed it.
   That is **not demonstrated**: the runs taken as converged covered only 35–43 µs of physical time. Later runs still
   show large wall-temperature errors that depend on the time-step factor and the shock smoothing; the cause has not
   been identified. Those later results are not part of this release.

The 1.0.0 files (`patches/ccx-2.23-fracture.patch`, `src_modificados/`, `results/`, `results-3d/`,
`validation/stock_vs_patched/`, the PDF in `docs/`) are kept only as a record. **Do not use their conclusions.**

## Validation: P91 small punch tests

Experiments: Gülçimen Çakan et al., *Materials* 10 (2017) 1185. Hardening curve from the authors' tensile tests.

- **Without damage** (stock CalculiX, build fixes only): peak force within **5.2 %** for the six thicknesses.
- **With damage and element deletion:** one constant (ε₀ = 1.58) calibrated on the 0.5 mm disc; the punch displacement
  at fracture of the other five discs is predicted with a **mean error of 4–5 %** (largest 8.4 %).
- A **3D quarter model** of the 0.5 mm disc with the same constant gives the same peak force as the 2D model and falls
  at 1.75 mm (experiment 1.745 mm).

<img src="validation/p91_small_punch/p91_3d_broken.png" alt="3D model of the P91 disc at fracture" width="600">

Details, assumptions, checks and limits: [`validation/p91_small_punch/`](validation/p91_small_punch).

## GDL disc (numerical only)

With standard Rice-Tracey settings, the corrected stress raises the peak force from 10–12 N to 15–16 N in the
axisymmetric model and from 13.2 N to 18.6 N in 3D. The result still depends on the mesh and **there is no experiment
to compare with**; the material data are not measured. See [`results-v1.1/gdl_standard/`](results-v1.1/gdl_standard).

## Patches

Apply in this order to the original 2.23 source ([`patches/v1.1/`](patches/v1.1)):

| Patch | What it does |
|---|---|
| `1-ccx-2.23-linux-build` | Only what is needed to compile on Linux / WSL |
| `2-ccx-2.23-bugfixes` | `*DAMAGE INITIATION` read as a material keyword; restart with damage; out-of-bounds access |
| `3-ccx-2.23-element-deletion` | Stock CalculiX already deletes damaged elements; this lets the run survive it: nodes with no element left are regularised, left out of the residual and of node-to-surface contact. `NOIMPACT=1` switches off the impact-energy increment rule |
| `4-ccx-2.23-damage-cauchy-after-1-3` | Triaxiality from the true stress |

`ccx-2.23-damage-cauchy-alone.patch` is patch 4 for the unmodified source.

## Build (Ubuntu / WSL)

```bash
sudo apt install build-essential gfortran libspooles-dev libarpack2-dev liblapack-dev libblas-dev python3 python3-matplotlib
```

Download `ccx_2.23.src.tar.bz2` from <http://www.dhondt.de>, unpack it, and from `CalculiX/ccx_2.23`:

```bash
for p in 1 2 3 4; do patch -p1 < /path/to/repo/patches/v1.1/$p-*.patch; done
cp /path/to/repo/build/Makefile_WSL src/
cd src && touch date.pl && chmod +x date.pl && make -f Makefile_WSL
```

Checked: the four patches apply to the original source without rejects, the result builds, and the sources match the
ones used for the runs (except the compile-date strings).

All runs here used one core and SPOOLES:

```bash
export OMP_NUM_THREADS=1 CCX_NPROC_EQUATION_SOLVER=1 NOIMPACT=1 GFORTRAN_UNBUFFERED_PRECONNECTED=y
```

(`GFORTRAN_UNBUFFERED_PRECONNECTED` keeps the deletion messages in time order in the log.)

## Known limitations of the patches

- Tested only on: a bar (`C3D8`), axisymmetric discs (`CAX8`, `CAX8R`), 3D discs (`C3D10`; `C3D20R` with `C3D15`).
- The dead-node regularisation exists only for SPOOLES; the dead-node exclusion only for node-to-surface contact.
- Faces exposed by deletion do not take part in contact.
- If `*MODEL CHANGE` removes and adds back elements in a run with damage, their nodes may stay marked as dead.
- With the 1.0.0 numerical limits, the 3D GDL model stops at 2.73 mm with these patches (the 1.0.0 contact search is
  not included). With standard settings it completes.
- **Stock 2.23 bug found, not fixed here:** in `*DYNAMIC`, a model mixing `C3D15` and `C3D20R` reserves only 9
  integration points and crashes at start (`allocation.f`). Workaround used: declare some fully fixed elements `C3D20`.

## Optional CFD diagnostics patch

[`patches/ccx-2.23-cfd-debug.patch`](patches/ccx-2.23-cfd-debug.patch) is the instrumentation of the earlier study of
the compressible CFD solver. It is not needed for fracture. See correction 4 above.

## How to cite

> Pereda, A. (2026). *Small punch fracture with CalculiX 2.23: damage and element deletion* (v1.1.0). Zenodo.
> <https://doi.org/10.5281/zenodo.24637705>

Machine-readable metadata: [`CITATION.cff`](CITATION.cff).

## Use of AI

Code, calculations and text of this version were prepared with the help of an AI assistant (Claude); the author is
responsible for them.

## License

CalculiX is free software under **GPL v2**; the patches and this repository use the same license
([`LICENSE`](LICENSE), [`NOTICE.md`](NOTICE.md)). Experimental P91 data points were read from the figures of the open
access (CC BY 4.0) article cited above.
