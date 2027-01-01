# Pilot scripts

These exploratory scripts produced the pilot and simulation figures in the analysis plan. They were written for speed and will be replaced by a tested package. Run each one from a folder that holds the NHANES files in `data/nhanes`.

| Script | Produces | Example arguments |
|---|---|---|
| `pilot_shares.py` | Worse-ear share for four outcomes, 2011-12 | `ama` |
| `interval_check.py` | Corrected intervals for the pilot shares, 2011-12 | none |
| `bias_checks.py` | Effect of the 25 dB cutoff and of measurement error | `floor` or `sim` |
| `hearing_aid_check.py` | Pilot result with and without hearing-device users | none |
| `power_simulation.py` | Power and false positives for the two confirmation surveys | `formula 0.49 21` |
| `power_without_device_users.py` | The same, leaving out device users | `formula 0.49 31` |

## Known problems

The bootstrap in `pilot_shares.py` draws as many sampling units per stratum as the survey holds. With two or three units per stratum this understates the variance, by half when there are two. `interval_check.py` draws one unit fewer and rescales the weights, which widens every interval.

`hearing_aid_check.py` and `power_without_device_users.py` load whole questionnaire files and then use only the hearing-device item. The package replaces this with a loader that removes the closed answers as the file is read.
