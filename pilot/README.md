# Pilot scripts

These exploratory scripts produced the pilot and simulation figures in the analysis plan. They were written for speed and will be replaced by a tested package. Run each one from a folder that holds the NHANES files in `data/nhanes`.

| Script | Produces | Example arguments |
|---|---|---|
| `pilot_shares.py` | Worse-ear share for four outcomes, 2011-12 | `ama` |
| `bias_checks.py` | Effect of the 25 dB cutoff and of measurement error | `floor` or `sim` |
| `hearing_aid_check.py` | Pilot result with and without hearing-device users | none |
| `power_simulation.py` | Power and false positives for the two confirmation surveys | `formula 0.49 21` |
| `power_without_device_users.py` | The same, leaving out device users | `formula 0.49 31` |
