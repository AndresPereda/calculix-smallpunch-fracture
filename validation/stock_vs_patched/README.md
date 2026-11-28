# Stock CalculiX 2.23 vs. the patch: what each part is needed for

This test documents, step by step, **where the 2D example of this repository runs into difficulties with CalculiX 2.23
without the patch, and which part of the patch addresses each one.** It was done by adding the patched files to the original
source cumulatively, one group at a time, and running the same model at every level.

![Stock-like level 2 vs. full patch](stock_L2_vs_patched.png)

## Method

- **Model:** the coarse-mesh 2D example of the main README
  (`axi2d.py ... cstiff=100 ig=9 full=1 dens_gdl=1.9e-5 dr=0.05 nz=8`). The `.inp` is byte-identical to the one of the reference run.
- **Base build ("stock"):** the original CalculiX 2.23 source plus only the six files that make it compile on Linux/WSL
  (`move.f`, `ccx_2.23.c`, `ccx_2.23step.c`, `readnewmesh.c`, `results.c`, `system.h`; see the main README). They contain no fracture logic.
- **Levels:** each level adds files from [`../../src_modificados/fracture/`](../../src_modificados/fracture) on top of the previous one.
- **Settings at all levels:** `OMP_NUM_THREADS=1 CCX_NPROC_EQUATION_SOLVER=1 NOIMPACT=1 DAMCAP=0.995 DDMAX=0.01 DELMAX=1`.
  Levels that do not contain the code that reads these variables simply ignore them.
- One core, same machine. Logs: [`logs/`](logs).

## Results

| Level | Files added | What happens | Evidence |
|---|---|---|---|
| **0** stock | — | the **input is not accepted** at start: `*ERROR in calinput: a damage initiation model was defined for material SURFACE_INTERACTION-1 for which no equivalent strain is calculated.` | [`L0_stock_input_error.log`](logs/L0_stock_input_error.log) |
| **1** | `calinput.f` | The run starts. At the **first contact** (step time 0.03392) the impact rule limits the increment (`*INFO in checkimpacts: due to impact rules the maximum allowed time increment has been changed to…`) and the increment is cut to 1e-11 without converging (45 re-attempts, stopped by hand). | [`L1_calinput_fix.sta`](logs/L1_calinput_fix.sta), [`L1_checkimpacts_message.txt`](logs/L1_checkimpacts_message.txt) |
| **2** | + `checkconvergence.c`, `checkimpacts.f`, `allocation.f`, `extrapolate.f` | Completes the 3 mm of travel, but the specimen **never breaks**: no element is deleted; the force peaks at 30.0 N at 2.61 mm and is still 24.4 N at 3 mm (full patch: 18.1 N at 2.19 mm, then it drops to ≈ 6 N). | [`L2_plus_impact_memory_fixes.sta`](logs/L2_plus_impact_memory_fixes.sta), [`L2_force_vs_displacement.csv`](logs/L2_force_vs_displacement.csv) |
| **3** | + `calcdamage.f`, `mechmodel.f` | The first element is deleted (step time 0.08844, increment 193) and the solver **terminates** right after: exit code 255 and `matrix found to be singular` in `spooles.out`. | [`L3_plus_damage_deletion.sta`](logs/L3_plus_damage_deletion.sta), [`L3_spooles.out`](logs/L3_spooles.out), [`L3_exit_code.txt`](logs/L3_exit_code.txt), [`L3_log_tail.txt`](logs/L3_log_tail.txt) |
| **4** | + `spooles.c` | Passes the first deletion (46 deletion events), but at step time 0.09224 (increment 239) the iterations stop converging (20 iterations; `too slow convergence; the increment size is decreased…`) and the increment is cut to about 1e-11 (23 re-attempts are logged in the `.sta`; the run then ends by itself with `*ERROR: increment size smaller than minimum`). | [`L4_plus_spooles_fix.sta`](logs/L4_plus_spooles_fix.sta), [`L4_log_tail.txt`](logs/L4_log_tail.txt) |
| **Full patch** | + `nonlingeo.c`, `gencontelem_n2f.f` (and the rest) | Completes the 3 mm: peak 18.07 N at 2.19 mm, specimen fractured (see the main README and [`../../results/coarse_dr0.05_nz8/`](../../results/coarse_dr0.05_nz8)). | main README |

## What this shows, and what it does not

- Levels 0 and 3 stop with a clear error (input not accepted; singular matrix), so those two points and their fixes
  (`calinput.f`; the regularisation of dead nodes in `spooles.c`) are directly demonstrated for this model.
- Level 1 is the "increment collapses at contact" problem that `NOIMPACT=1` removes (`checkconvergence.c`, `checkimpacts.f`).
- Level 2 shows that, without the damage/deletion changes (`calcdamage.f`, `mechmodel.f`), this model completes but **does not fracture**.
- Level 4 stalls after several deletions. This is consistent with the description in the main README of the remaining fixes
  (`nonlingeo.c`: nodes without live elements excluded from the convergence residual; `gencontelem_n2f.f`: dead slave nodes
  generate no contact), but **those two files were not tested separately**, so it is not shown which of them (or both) removes this stall.
- The levels are **cumulative and ordered**: a different order could attribute a failure to a different file. Only one model
  (2D, coarse mesh), one machine and one run per level were tested. The 3D model was not tested with stock CalculiX.
- The patched files also carry `DBG_*` messages (the deletion count above comes from them); they are not needed for the fracture logic.

## Reproducing a level

From a clean CalculiX 2.23 source (see the main README for the build), copy the compile-only files and then the files of the
level you want from `src_modificados/fracture/` into `CalculiX/ccx_2.23/src/`, rebuild with `build/Makefile_WSL`, generate the `.inp`
as in the main README and run it with the settings above. For example, level 3:

```bash
cd CalculiX/ccx_2.23/src
S=/path/to/this/repo/src_modificados/fracture
cp $S/{move.f,ccx_2.23.c,ccx_2.23step.c,readnewmesh.c,results.c,system.h} .                 # compile-only (level 0)
cp $S/calinput.f .                                                                            # level 1
cp $S/{checkconvergence.c,checkimpacts.f,allocation.f,extrapolate.f} .                        # level 2
cp $S/{calcdamage.f,mechmodel.f} .                                                            # level 3
cp /path/to/this/repo/build/Makefile_WSL . && touch date.pl && chmod +x date.pl && make -f Makefile_WSL
```
