"""Step 1. What the measured table contains: rows, columns, and the type of every variable.

Input : 02_实测数据提取/data/phase1_soil_long.csv, phase1_samples.csv, phase1_determinands.csv (Phase 1 soil results as printed
        in Arup 2021, Seg005 p.28-63); 03_孔位定位核实/data/holes_master.csv; 23 grid.
Output: data/variable_inventory.csv      one row per variable (sample attributes + every determinand)
        checks/01_value_classes.csv      how results are written (number / below detection limit / text)
        checks/01_group_summary.csv      by determinand group
        checks/01_record_issues.csv      records that need a cleaning decision
        checks/01_inventory_log.txt
Nothing is changed here. No random numbers.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/01_inventory.py
"""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))      # -I does not add the script folder
from common import D_MEASURED, DATA, CHECKS, Log, read_long, read_samples, hole_table

say = Log("01_inventory_log.txt")
L = read_long()
S = read_samples()
D = pd.read_csv(os.path.join(D_MEASURED, "phase1_determinands.csv"), dtype=str, keep_default_na=False)
H = hole_table()


def cls(v):
    if v == "":
        return "blank"
    if v.startswith("<"):
        return "below detection limit"
    try:
        float(v.replace(",", ""))
        return "number"
    except ValueError:
        return "text"


L["value_class"] = L.value_raw.map(cls)
mg = L[L.strata == "MG"]
say("rows (sample x determinand results):", len(L), "; samples:", L.sample_col_index.nunique(), "; determinands with results:", L.det_id.nunique())
say("samples by stratum:", S.strata.value_counts().to_dict())
say("Made Ground: samples", mg.sample_col_index.nunique(), "; holes", mg.hole_id.nunique(), "; results", len(mg))

# 1. how results are written
vc = pd.DataFrame({"all strata": L.value_class.value_counts(), "Made Ground": mg.value_class.value_counts()}).fillna(0).astype(int)
vc.loc["total"] = vc.sum()
vc["share all strata"] = (vc["all strata"] / vc.loc["total", "all strata"]).round(3)
vc["share Made Ground"] = (vc["Made Ground"] / vc.loc["total", "Made Ground"]).round(3)
vc.index.name = "how the result is written"
vc.to_csv(os.path.join(CHECKS, "01_value_classes.csv"))
say("\n== how results are written ==\n" + vc.to_string())

# 2. variable inventory
rows = [
    dict(variable="hole_id", source="sample table header", kind="label", note="identifier; not a model input"),
    dict(variable="easting, northing", source="03_孔位定位核实/data/holes_master.csv", kind="continuous", note="recovered from drawings, about 0.5 m for standard holes"),
    dict(variable="depth_m", source="sample table header", kind="continuous", note="depth of the sample below ground"),
    dict(variable="strata", source="sample table header", kind="category", note="MG, ALV, PEAT, RTD, LMBE, TS, CHALK"),
    dict(variable="date_sampled", source="sample table header", kind="date", note="not used as an input"),
    dict(variable="zone", source="Arup Drawing 50 via 23 grid", kind="category", note="North, Central, Texaco, Dagenham Breach"),
]
names = D[D.row_type == "determinand"].set_index("det_id")
dup_names = names.determinand[names.determinand.duplicated(keep=False)]
for det, q in names.iterrows():
    m = mg[mg.det_id == det]
    cl = m.value_class.value_counts()
    n_num, n_bdl, n_txt = int(cl.get("number", 0)), int(cl.get("below detection limit", 0)), int(cl.get("text", 0))
    det_vals = m.value_num[m.value_class == "number"]
    if n_txt and not n_num and not n_bdl:
        kind = "yes-no" if set(m.value_raw.unique()) <= {"Detected", "Not-detected"} else "category"
    else:
        kind = "continuous"
    others = sorted(set(dup_names.index[dup_names == q.determinand]) - {det})
    rows.append(dict(variable=q.determinand, det_id=det, group=q.group, unit=q.unit, detection_limit=q.lod, source="Arup 2021 Seg005 p.28-63",
                     kind=kind, mg_samples_tested=len(m), mg_detected=n_num, mg_below_detection_limit=n_bdl, mg_text=n_txt,
                     share_below_detection_limit=round(n_bdl / len(m), 3) if len(m) else np.nan,
                     min_detected=det_vals.min() if n_num else np.nan, median_detected=det_vals.median() if n_num else np.nan,
                     max_detected=det_vals.max() if n_num else np.nan, same_name_as=";".join(others)))
V = pd.DataFrame(rows)
V.to_csv(os.path.join(DATA, "variable_inventory.csv"), index=False)
dv = V[V.det_id.notna()]
say("\nvariables listed:", len(V), "(sample attributes", int(V.det_id.isna().sum()), "+ determinands", len(dv), ")")
say("determinand kinds:", dv.kind.value_counts().to_dict())
say("note: row A059 'TIC' is a text row of the print (3 Made Ground entries 'PAHs'); it is counted among the results above and is not "
    "listed as a determinand, so the group table adds up to 3 results fewer and the print holds 255 rows for 254 determinands")
say("determinands never tested in Made Ground:", int((dv.mg_samples_tested == 0).sum()),
    "; tested but never detected:", int(((dv.mg_samples_tested > 0) & (dv.mg_detected == 0) & (dv.mg_text == 0)).sum()),
    "; detected at least once:", int((dv.mg_detected > 0).sum()))

# 3. by group
dv = dv.assign(group=dv.group.replace("", "(no group heading)"))
G = dv.groupby("group").agg(determinands=("det_id", "size"), results=("mg_samples_tested", "sum"), detected=("mg_detected", "sum"),
                            below_detection_limit=("mg_below_detection_limit", "sum"), text=("mg_text", "sum"),
                            never_detected=("mg_detected", lambda s: int((s == 0).sum()))).reset_index()
G["share_below_detection_limit"] = (G.below_detection_limit / G.results.replace(0, np.nan)).round(3)
G = G.sort_values("results", ascending=False)
G.to_csv(os.path.join(CHECKS, "01_group_summary.csv"), index=False)
say("\n== by determinand group (Made Ground) ==\n" + G.to_string(index=False))

# 4. records that need a decision
iss = []
yr = S.date_sampled.str[-4:]
for _, r in S[yr != "2020"].iterrows():
    iss.append(dict(issue="sampling date outside the 2020 investigation", record="%s %.2f m (%s)" % (r.hole_id, r.depth_m, r.strata), as_printed=r.date_sampled))
for (det, name), m in L[L.value_class == "text"].groupby(["det_id", "determinand"]):
    for v, n in m.value_raw.value_counts().items():
        iss.append(dict(issue="text in a result cell", record="%s %s" % (det, name), as_printed=v, count=int(n)))
for name in sorted(set(dup_names)):
    ids = list(dup_names.index[dup_names == name])
    both = L[L.det_id.isin(ids)].groupby("sample_col_index").det_id.nunique()
    iss.append(dict(issue="same determinand reported in two suites", record=name, as_printed=";".join(ids), count=int((both > 1).sum())))
cell_n = H[H.hole_id.isin(mg.hole_id.unique())].groupby("cell_id").hole_id.apply(list)
for c, hs in cell_n[cell_n.map(len) > 1].items():
    iss.append(dict(issue="Made Ground holes sharing one 5 m cell", record=c, as_printed=";".join(hs), count=len(hs)))
for h in sorted(set(mg.hole_id.unique()) - set(H.hole_id[H.cell_id != ""])):
    iss.append(dict(issue="Made Ground hole without a grid cell", record=h))
I = pd.DataFrame(iss)
I.to_csv(os.path.join(CHECKS, "01_record_issues.csv"), index=False)
say("\n== records that need a cleaning decision ==\n" + I.groupby("issue").size().to_string())
say("\nMade Ground samples per hole:", mg.drop_duplicates("sample_col_index").groupby("hole_id").size().value_counts().sort_index().to_dict())
say("Made Ground holes:", mg.hole_id.nunique(), "; grid cells holding them:", H[H.hole_id.isin(mg.hole_id.unique())].cell_id.nunique())
