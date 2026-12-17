"""Step 3a. Writing each kind of variable as numbers between 0 and 1.

  yes-no      -> 0 / 1
  category    -> one yes-no column per class (zone; asbestos mineral)
  ordered     -> class index divided by the highest index (level: 0, 0.5, 1); keeps order, assumes equal steps
  continuous  -> concentrations: log10, then (x - min) / (max - min); other continuous variables: (x - min) / (max - min)
                 min and max are taken from the Phase 1 Made Ground samples and stored in data/encoding_table.csv
  not tested  -> left empty; nothing is filled in. The concentration columns also carry a tested yes-no column.
                 Asbestos content is quantified only where the screen detected asbestos: in the 92 Made Ground samples
                 with a negative screen it is empty with tested = 0, and asb_detected = 0 says that none was found.
Concentrations are scaled on a log scale because they are strongly skewed: skewness 3.7 to 9.7 on the raw scale and
-0.2 to 2.3 after log10 (checks/03_distribution_type.csv).
Min and max come from all Made Ground samples. If part of the holes is later held back to test a model, the scale has
to be taken from the training holes only; values of another dataset can fall outside 0-1.

Input : data/samples_clean.csv, data/holes_clean.csv (written by 03_clean.py)
Output: data/encoding_table.csv, data/samples_encoded.csv (Made Ground samples), data/holes_encoded.csv, checks/06_encode_log.txt
No random numbers. Run: D:/anaconda3/python.exe -X utf8 -I scripts/06_encode.py
"""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, ZONES, Log

say = Log("06_encode_log.txt")
T = pd.read_csv(os.path.join(DATA, "samples_clean.csv"))
MG = T[T.strata == "MG"].reset_index(drop=True)
Hc = pd.read_csv(os.path.join(DATA, "holes_clean.csv"))
CONC = ["As", "Pb", "BaP", "CN", "BaA", "BbF", "DBA", "PCB118", "TPH", "asb_pct"]
LINEAR = ["depth_m", "pH", "TOC", "moisture"]
YESNO = ["asb_detected", "asb_chrysotile", "asb_amosite", "asb_crocidolite", "asb_anthophyllite"]
ENC = []


def encode(df, level_from, depth_cols):
    out = df[[c for c in ("sample_col_index", "hole_id", "cell_id") if c in df]].copy()
    for z in ZONES:
        out["zone_" + z] = (df.zone == z).astype(int)
    for c in depth_cols:
        p = PAR["depth_m"]
        out[c + "_n"] = ((df[c] - p[0]) / (p[1] - p[0])).round(4)
    for c in CONC:
        lo, hi = PAR[c]
        out[c + "_n"] = ((np.log10(df[c]) - np.log10(lo)) / (np.log10(hi) - np.log10(lo))).round(4)
        out[c + "_tested"] = df[c].notna().astype(int)
        out[c + "_bdl"] = df[c + "_bdl"]
    for c in LINEAR[1:]:
        lo, hi = PAR[c]
        out[c + "_n"] = ((df[c] - lo) / (hi - lo)).round(4)
    for c in YESNO:
        out[c] = df[c]
    if level_from is not None:
        out["level_n"] = (df[level_from] / 2).round(2)
    return out


PAR = {}
for c in CONC:
    x = MG[c].dropna()
    PAR[c] = (float(x.min()), float(x.max()))
    ENC.append(dict(variable=c, kind="continuous (concentration)", written_as=c + "_n", transform="log10 then min-max", scale_min=x.min(), scale_max=x.max(),
                    scale_from="Phase 1 Made Ground samples, n=%d" % len(x), extra_columns=c + "_tested;" + c + "_bdl",
                    note="minimum is the detection limit" if (MG[c + "_bdl"] == 1).any() else "minimum is the lowest detected value"))
for c in LINEAR:
    x = MG[c].dropna()
    PAR[c] = (float(x.min()), float(x.max()))
    ENC.append(dict(variable=c, kind="continuous", written_as=c + "_n", transform="min-max", scale_min=x.min(), scale_max=x.max(),
                    scale_from="Phase 1 Made Ground samples, n=%d" % len(x)))
ENC.append(dict(variable="zone", kind="category", written_as=";".join("zone_" + z for z in ZONES), transform="one yes-no column per class", scale_min=0, scale_max=1,
                scale_from="Arup Drawing 50 via the 5 m grid (folder 06)"))
for c in YESNO:
    ENC.append(dict(variable=c, kind="yes-no", written_as=c, transform="0 / 1", scale_min=0, scale_max=1, scale_from="printed rows A004, A005",
                    note="empty where asbestos was not screened"))
ENC.append(dict(variable="level", kind="ordered (low, medium, high)", written_as="level_n", transform="class index / 2", scale_min=0, scale_max=1,
                scale_from="arsenic, lead, benzo(a)pyrene against C4SL POSpark and commercial values (study setting, 2026-12-03; folder 05)",
                note="assumes equal steps between classes; hole table only"))
E = pd.DataFrame(ENC)
E.to_csv(os.path.join(DATA, "encoding_table.csv"), index=False)
say(E[["variable", "kind", "transform", "scale_min", "scale_max"]].to_string(index=False))

Se = encode(MG, None, ["depth_m"])
Se.to_csv(os.path.join(DATA, "samples_encoded.csv"), index=False)
He = encode(Hc, "level", ["depth_min_m", "depth_max_m"])
He.to_csv(os.path.join(DATA, "holes_encoded.csv"), index=False)
num = He.select_dtypes("number")
say("\nsamples_encoded:", Se.shape, "; holes_encoded:", He.shape)
say("range check, holes table: min", float(num.min().min()), "max", float(num.max().max()))
say("columns with empty cells (not tested):", {c: int(v) for c, v in He.isna().sum().items() if v})
ex = He[He.hole_id == "BH002"].iloc[0]
say("\nexample, BH002:", {k: (v if isinstance(v, str) else float(v)) for k, v in ex.items() if k in
                          ("hole_id", "zone_North", "zone_Central", "zone_Texaco", "zone_Breach", "depth_max_m_n", "As_n", "Pb_n", "BaP_n", "asb_detected", "level_n")})
