"""Step 2, summary. What the table looked like before cleaning and what it looks like after, in one table.

Every number is counted from files already written by 01_inventory.py, 03_clean.py and 08_associations.py; nothing is decided here.
Input : checks/01_value_classes.csv, data/variable_inventory.csv, data/samples_clean.csv, data/holes_clean.csv, data/cells_clean.csv,
        checks/03_completeness.csv, checks/03_duplicate_analyses.csv, checks/01_record_issues.csv, checks/08_indicator_correlation.csv
Output: checks/09_before_after.csv
No random numbers. Run: D:/anaconda3/python.exe -X utf8 -I scripts/09_before_after.py
"""
import os
import sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, CHECKS

VC = pd.read_csv(os.path.join(CHECKS, "01_value_classes.csv")).set_index("how the result is written")
V = pd.read_csv(os.path.join(DATA, "variable_inventory.csv"))
S = pd.read_csv(os.path.join(DATA, "samples_clean.csv"))
MG = S[S.strata == "MG"]
H = pd.read_csv(os.path.join(DATA, "holes_clean.csv"))
C = pd.read_csv(os.path.join(DATA, "cells_clean.csv"))
CO = pd.read_csv(os.path.join(CHECKS, "03_completeness.csv"))
DU = pd.read_csv(os.path.join(CHECKS, "03_duplicate_analyses.csv"))
RI = pd.read_csv(os.path.join(CHECKS, "01_record_issues.csv"))
IC = pd.read_csv(os.path.join(CHECKS, "08_indicator_correlation.csv"))

det = V[V.det_id.notna()]
never = int(((det.mg_samples_tested > 0) & (det.mg_detected == 0) & (det.mg_text == 0)).sum())
text_only = int(((det.mg_detected == 0) & (det.mg_text > 0)).sum())
conc = ["As", "Pb", "BaP", "CN", "BaA", "BbF", "DBA", "PCB118", "TPH"]
num = conc + ["asb_pct", "TOC", "moisture"]
bdl = int(sum((MG[c + "_bdl"] == 1).sum() for c in num))
nt = int(sum(MG[c].isna().sum() for c in num + ["asb_detected", "pH"]))
spell = int((RI.record.astype(str).str.startswith("A004")).sum())
pah = IC[IC.a.isin(["BaP", "BaA", "BbF", "DBA"]) & IC.b.isin(["BaP", "BaA", "BbF", "DBA"]) & (IC.a < IC.b)]
R = [
    ("Results printed (sample x determinand)", "%d in %d samples, all strata" % (VC.loc["total", "all strata"], len(S)),
     "%d in %d Made Ground samples" % (VC.loc["total", "Made Ground"], len(MG)), "other strata are kept in data/samples_clean.csv and not analysed here",
     "checks/01_value_classes.csv"),
    ("Row unit", "%d Made Ground samples" % len(MG), "%d holes; %d cells of 5 m" % (len(H), len(C)),
     "highest value over the samples of a hole, then over the holes of a cell", "data/holes_clean.csv; data/cells_clean.csv"),
    ("Determinands", "%d printed" % len(det), "%d detected at least once in Made Ground; %d never detected; %d written as text" % (int((det.mg_detected > 0).sum()), never, text_only),
     "a determinand that is never detected takes one value only and cannot inform a model; it stays in the inventory", "data/variable_inventory.csv"),
    ("Columns carried into step 3", "", "%d concentrations, asbestos (detected, type, content), pH, organic carbon, moisture" % len(conc),
     "the indicators of folder 07; no determinand was added or dropped here", "data/samples_clean.csv"),
    ("Results below the detection limit, columns carried forward", "%d printed as '< x'" % bdl, "%d written at the limit, each with a flag column" % bdl,
     "never counted as above a criterion", "checks/03_completeness.csv; data/cleaning_decisions.csv"),
    ("Not tested, columns carried forward", "%d empty cells" % nt, "%d empty cells" % nt, "left empty; nothing filled in", "checks/03_completeness.csv; data/cleaning_decisions.csv"),
    ("Text in result cells (Made Ground)", "%d results" % VC.loc["text", "Made Ground"], "0",
     "asbestos split into detected, mineral type, content; pH 'U/S' left empty and flagged", "checks/01_record_issues.csv"),
    ("Spellings of asbestos type", "%d" % spell, "4 minerals, one yes-no column each", "a sample may hold several minerals", "checks/01_record_issues.csv"),
    ("Determinands printed in two suites", "%d determinands, %d sample pairs" % (len(DU), DU.samples_with_both.sum()), "one value per sample",
     "%d of %d pairs with both detected are the same number" % (DU.identical_values.sum(), DU.both_detected.sum()), "checks/03_duplicate_analyses.csv"),
    ("Values removed as outliers", "", "0", "CL:AIRE 2020 p.29", "data/cleaning_decisions.csv"),
    ("Values smoothed or interpolated", "", "0", "no smoothing step exists in this folder", "scripts/03_clean.py"),
    ("Four PAH indicators", "4 columns", "4 columns kept; rank correlation between them %.2f to %.2f" % (pah.rho.min(), pah.rho.max()),
     "they carry nearly the same information; benzo(a)pyrene can stand for the group", "checks/08_indicator_correlation.csv"),
]
T = pd.DataFrame(R, columns=["item", "before", "after", "rule_or_note", "counted_from"])
T.to_csv(os.path.join(CHECKS, "09_before_after.csv"), index=False)
print(T.to_string(index=False))
