# GDL small punch with standard Rice-Tracey settings

**Numerical results only: there is no experiment to compare with, and the material data are not measured.**

![Force curves](gdl_force_curves.png)

Same inputs as version 1.0.0 (2D coarse and fine are identical to `results/*/axi.inp`; the 3D input is
`3d/single_v3d-b.inp.gz` with `*OUTPUT, FREQUENCY=20` instead of 1). Only the solver and its settings change:
patches v1.1, `NOIMPACT=1`, **no** `DDMAX`, `DAMCAP` or `DELMAX`.

"Uncorrected" = patches 1–3 (stress as in stock 2.23). "Corrected" = patches 1–4.

| Model | Uncorrected peak | Corrected peak | Corrected, half increment | First deletions (corrected) |
|---|---|---|---|---|
| 2D coarse (0.05 mm, 8 layers) | 11.74 N at 1.69 mm | 16.36 N at 1.86 mm | 15.64 N | centre |
| 2D fine (0.03 mm, 12 layers) | 10.23 N at 1.59 mm | 15.38 N at 1.77 mm | 14.56 N | die edge, then centre |
| 2D finer (0.02 mm, 18 layers) | 12.16 N at 1.65 mm | 14.96 N at 1.72 mm | – | die edge, then centre |
| 3D (`C3D10`) | 13.17 N at 1.72 mm | 18.60 N at 1.89 mm | – | centre |

In the uncorrected runs fracture starts at the die edge.

## What not to conclude

- **The mesh has not converged:** the corrected 2D peak keeps falling with refinement and the place where fracture
  starts changes.
- Halving the increment changes the peak by about 5 %.
- In the finer 2D mesh the clamp starts at r = 1.96 mm instead of 1.95 mm (no node at 1.95).
- The 3D force was stored only every 20 increments: before rupture there is one point about every 0.3 mm (dots in the
  figure; the straight lines in between are not results), and the peak is just the highest stored point. Its closeness
  to the 18.5 N of version 1.0.0 is a coincidence: the settings and the stress used for damage are different.
- Rupture is sudden and the density is inflated (× 10⁴ in 2D, × 10³ in 3D): after the first large drop the curves are
  dominated by inertia and should not be interpreted.

## Reproduce

From the repository root, with the patched solver:

```bash
export CCX=/path/to/ccx_2.23_WSL OMP_NUM_THREADS=1 CCX_NPROC_EQUATION_SOLVER=1 NOIMPACT=1 GFORTRAN_UNBUFFERED_PRECONNECTED=y
mkdir -p runs/axi-std && python3 axisymmetric/axi2d.py runs/axi-std/axi.inp cstiff=100 ig=9 full=1 dens_gdl=1.9e-5 dr=0.05 nz=8
(cd runs/axi-std && $CCX axi > run.log)
python3 axisymmetric/analysis/axi_analyze.py std
```

Fine: `dr=0.03 nz=12`. Finer: `dr=0.02 nz=18`. Half increment: halve the first and last values of the line below
`*DYNAMIC`. 3D (about 23 h): decompress `3d/single_v3d-b.inp.gz`, set `*OUTPUT, FREQUENCY=20`, run with the same
variables (`3d_run_command.sh`).

Files: `2d_*.csv` and `3d_*.csv` (punch travel in mm, force in N).
