"""Sample counts quoted in the analysis plan. Reads the hearing tests and ages only."""

import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
D = "data/nhanes/"
SURVEYS = {
    "2011-12": ("DEMO_G", "AUX_G", 20, 69),
    "2015-16": ("DEMO_I", "AUX_I", 20, 69),
    "2017-20": ("P_DEMO", "P_AUX", 70, 150),
}
RETEST = {"500": "5C", "1K1": "1K1", "2K": "2K", "3K": "3K"}
levels = lambda s: s.replace(888, np.nan).mask(lambda z: z == 666, 125)
required = absent = 0
for name, (demo, aux, low, high) in SURVEYS.items():
    d = pd.read_sas(f"{D}{demo}.xpt")[["SEQN", "RIDAGEYR"]]
    d = d.merge(pd.read_sas(f"{D}{aux}.xpt"), on="SEQN")
    d = d[d.RIDAGEYR.between(low, high)]
    first = {(h, e): levels(d[f"AUXU{h}{e}"]) for h in RETEST for e in "RL"}
    again = {(h, e): levels(d[f"AUXR{r}{e}"]) for h, r in RETEST.items() for e in "RL"}
    used = pd.concat({k: again[k].combine_first(first[k]) for k in first}, axis=1)
    full = used.notna().all(axis=1)
    need = gap = pd.Series(False, index=d.index)
    asked = lacking = 0
    for h in RETEST:
        diff = first[h, "R"] - first[h, "L"]
        gap = gap | (diff.abs() >= 50)
        for e, sign in (("R", 1), ("L", -1)):
            trigger = sign * diff >= (25 if h in ("500", "1K1") else 40)
            missing = trigger & again[h, e].isna()
            need = need | missing
            asked += int((trigger & full).sum())
            lacking += int((missing & full).sum())
    ears = pd.DataFrame({e: used.xs(e, axis=1, level=1).mean(axis=1) for e in "RL"})[full]
    deaf = int(((ears.max(axis=1) >= 80) & (ears.min(axis=1) < 35)).sum())
    print(
        f"{name}: tested {len(d)}, complete {int(full.sum())}, retests required {asked}, "
        f"missing {lacking}, no retest or 50 dB gap {int((need | gap)[full].sum())}, "
        f"near-total loss in one ear {deaf}"
    )
    required += asked
    absent += lacking
print(f"all surveys: {absent}/{required} required retests missing ({absent / required:.0%})")
