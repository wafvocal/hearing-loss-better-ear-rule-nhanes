# Pilot scripts

These exploratory scripts produced the pilot and simulation figures in the analysis plan. They were written for speed, and the tested package in `src/ear_rule` has replaced them. Run each one from a folder that holds the NHANES files in `data/nhanes`.

| Script | Produces | Example arguments |
|---|---|---|
| `sample_counts.py` | Sample sizes, missing retests and large ear gaps in each survey | none |
| `pilot_shares.py` | Worse-ear share for four outcomes, 2011-12 | `ama` |
| `interval_check.py` | Corrected intervals for the pilot shares, 2011-12 | none |
| `bias_checks.py` | Effect of the 25 dB cutoff and of measurement error | `floor` or `sim` |
| `hearing_aid_check.py` | Pilot result with and without hearing-device users | none |
| `power_simulation.py` | Power and false positives for the two confirmation surveys | `formula 0.49 21` |
| `power_without_device_users.py` | The same, leaving out device users | `formula 0.49 31` |
| `curvature_check.py` | First test and revised test under curved effects; pilot results | `pilot` or `sqrt 0.1667 2 200` |
| `index_test_power.py` | False positives and power of the revised test, nine effect shapes | `linear 0.49 110 160` |
| `share_range.py` | Ear shares the pilot allows; chance of supporting 5:1 | `pilot` or `linear 0.16667 5 200` |
| `shape_check.py` | Test that allows any curve within each ear; pilot result by starting level | `pilot`, `start` or `linear 0.49 210 120` |

## Known problems

The bootstrap in `pilot_shares.py` draws as many sampling units per stratum as the survey holds. With two or three units per stratum this understates the variance, by half when there are two. `interval_check.py` draws one unit fewer and rescales the weights, which widens every interval.

`hearing_aid_check.py`, `power_without_device_users.py` and `index_test_power.py` used to load whole questionnaire files, although they needed only the hearing-device item. They now read that column alone, and a test keeps it so. The lines in this folder are long because the scripts are kept as they were first run.

These scripts read the files with the pandas reader, which turns an exact zero into a tiny positive number. Their filter on a weight above zero therefore keeps people who were interviewed only; the join with the hearing file drops them again, so no figure changes. The package reads with pyreadstat, which keeps zeros.

`shape_check.py`, `index_test_power.py` and the later power scripts stack the four cutoffs of the frustration scale instead of fitting the ordinal model the plan names. The shape check changes most, from 2.07 to 1.12. Use `results/pilot.json` and `results/simulations.json` for current figures.
