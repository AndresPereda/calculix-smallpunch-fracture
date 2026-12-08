# Small punch tests of P91 steel: model against published experiments

## Source of the experiments

B. Gülçimen Çakan, C. Soyarslan, S. Bargmann, P. Hähner, "Experimental and Computational Study of Ductile Fracture in
Small Punch Tests", *Materials* 10 (2017) 1185, <https://doi.org/10.3390/ma10101185> (open access, CC BY 4.0).
Six disc thicknesses. The points in `data/experiment_*.csv` were read by hand from their Figure 12 (about ± 0.02 kN).

Hardening: C. Soyarslan, B. Gülçimen, S. Bargmann, P. Hähner, *Int. J. Mech. Sci.* 106 (2016) 266–285,
<https://doi.org/10.1016/j.ijmecsci.2015.12.007> (tensile tests, data up to necking; beyond that the formula is an
extrapolation).

## Model

| Item | Value | Origin |
|---|---|---|
| Disc / punch / die hole | Ø 8 / Ø 2.5 / Ø 4 mm, 0.2 mm chamfer | article |
| Friction | 0.25 | article |
| Elasticity | E = 210 GPa, ν = 0.30 | article (K, G) |
| Plasticity | their flow curve | tensile tests |
| 45° chamfer; upper holder fixed from r = 2.2 mm | | **assumed** |
| Damage only in r ≤ 1.8 mm (the fixed face creates an artificial concentration at the clamp) | | **assumed** |

Axisymmetric `CAX8R`, elements 0.05 × 0.0625 mm, rigid punch and die, node-to-surface contact.
Damage: Rice-Tracey, ε_f = 1.65 ε₀ exp(−3η/2); an element is deleted when the damage reaches 1 at any of its points.
Fracture runs: implicit dynamics with the density multiplied by 10⁴.

**u90** = punch displacement at which the force has fallen to 90 % of its maximum.

## Results without damage (stock CalculiX, static)

| Thickness (mm) | 0.2 | 0.3 | 0.5 | 0.7 | 0.8 | 1.0 |
|---|---|---|---|---|---|---|
| Peak force, model (kN) | 0.641 | 1.015 | 1.851 | 2.835 | 3.318 | 4.223 |
| Peak force, experiment (kN) | 0.625 | 1.031 | 1.888 | 2.990 | 3.489 | 4.280 |
| Difference | +2.6 % | −1.6 % | −2.0 % | −5.2 % | −4.9 % | −1.3 % |

## Results with element deletion

ε₀ = 1.58 was calibrated on the **0.5 mm disc only** and fixed before running the others.

| Thickness (mm) | 0.2 | 0.3 | 0.5 | 0.7 | 0.8 | 1.0 |
|---|---|---|---|---|---|---|
| u90 experiment (mm) | 1.364 | 1.490 | 1.745 | 1.916 | 1.941* | 1.973 |
| u90 model, first drop (mm) | 1.478 | 1.589 | 1.749 | 1.838 | 1.870 | 1.966 |
| Difference | +8.4 % | +6.7 % | calibration | −4.1 % | −3.6 % | −0.4 % |
| u90 model, drop for good (mm) | 1.478 | 1.601 | 1.787 | 1.874 | 1.905 | 1.966 |
| Difference | +8.4 % | +7.5 % | +2.4 % | −2.2 % | −1.9 % | −0.4 % |

\* extrapolated: the experimental points end just above 90 %.

The force oscillates when the first elements break, so u90 can be read in two ways. Mean error of the five
predictions: **4.6 %** (first drop) or **4.1 %** (drop for good). Assuming instead that every disc breaks where the
0.5 mm one does would give +28, +17, −9, −10 and −12 %.

### 3D quarter model, 0.5 mm

![3D, 2D and experiment](p91_3d_vs_2d.png)

Same section mesh revolved over 90° (6 sectors, `C3D20R` with `C3D15` on the axis), same constant.
Peak 1.851 kN in both; 3D falls at 1.749–1.754 mm. This **checks the 2D model**; it is not a new prediction.
The 3D run also deletes the central element of the upper face early (1.70 mm, no visible force drop), which the 2D run
does much later; the reason has not been established. The die elements are declared `C3D20` to avoid a CalculiX crash
(see the main README).

![Broken 3D model](p91_3d_broken.png)

At fracture (punch travel 1.757 mm): a ring of deleted elements separates the central cap. The ring is complete because
the quarter model imposes symmetry, so this says nothing about how a real crack grows around the disc. In later frames
the loose cap flies away, an effect of the inertia in this dynamic run.

## Checks

| Check | Effect |
|---|---|
| Finer mesh (0.035 × 0.045 mm), 0.5 and 0.2 mm | u90 1.751 vs 1.749, 1.474 vs 1.478 |
| Density × 10³ instead of × 10⁴ | u90 1.691 vs 1.686 (ε₀ = 1.50) |
| Full integration `CAX8` instead of `CAX8R` | **u90 4 % earlier**; elements are also deleted on the upper face |
| Surface-to-surface contact (no damage) | **peak force 15 % lower, unexplained**; node-to-surface was chosen on the 0.5 mm case |

## Limits

- The model drops abruptly; the tests drop more gradually, above all at 0.2 and 0.3 mm. It predicts *when*, not how the
  crack grows.
- ε₀ is a fitted parameter for this mesh, flow curve and test, not a measured material property.
- Only two mesh sizes; no study of the number of sectors in 3D.
- Nothing here validates the GDL calculations.

## Reproduce

```bash
python3 spt_p91.py job.inp h=0.5 contact=n2s k=2e5 stick=1e4 freq=0 hz=0.0625 dyn=1 mscale=10000 ig=9 rt=1.58
NOIMPACT=1 OMP_NUM_THREADS=1 CCX_NPROC_EQUATION_SOLVER=1 ccx_2.23_WSL job > job.log
python3 force_from_dat.py job.dat curve.csv 180
```

Without damage: `python3 spt_p91.py job.inp h=0.5 contact=n2s k=2e5 stick=1e4 freq=0`.
3D: `python3 rev3d.py job.inp job3d.inp 6 4` (from the 2D input), run it the same way, factor 4 in `force_from_dat.py`
(the 3D run took about 6 h). Figures and table: `python3 plot_p91.py`.
3D picture: `python3 plot_3d_broken.py job3d.inp job3d.frd job3d.log p91_3d_broken.png 1.757` (run the 3D job with
`GFORTRAN_UNBUFFERED_PRECONNECTED=y`, so that the log is in time order).
