"""Three-level classification of Phase 1 Made Ground against two published C4SL values.

Setting of this paper (Jiajia, 2026-12-03); UK guidance does not define concentration tiers:
  low    below C4SL Public Open Space 2 (POSpark)
  medium from POSpark up to C4SL Commercial
  high   at or above C4SL Commercial
Applied to arsenic, lead and benzo(a)pyrene only. For these three substances the Commercial
value is the highest of the six C4SL land uses; for cadmium, chromium VI and benzene it is
below POSpark, so the two values cannot be used as lower/upper lines there (section 1 prints this).
Both lines are read from 02_实测数据提取/data/c4sl_values.csv (Policy Companion Document p13, 6 % SOM).
Total cyanide (Arup commercial GAC 168 mg/kg) and total TPH (WM3 line 1000 mg/kg) have a single
line each and are reported as flags, not as levels.

Inputs (read only):
  02_实测数据提取/data/c4sl_values.csv, phase1_soil_long.csv, phase1_samples.csv
  checks/hole_zone.csv, checks/mg_points_max.csv   (written by 01_zone_statistics.py)
Outputs (checks/):
  level_lines.csv          the two lines per substance, with source
  level_sample_bands.csv   Made Ground samples per band, per substance
  level_points.csv         one row per Made Ground location: level per substance, overall level, flags
  level_zone_summary.csv   locations per zone and overall level
  level_classification_log.txt
No random numbers. Run after 01:
  D:/anaconda3/python.exe -X utf8 -I scripts/02_level_classification.py
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
D_MEASURED = os.path.join(BASE, "02_实测数据提取", "data")
OUT = os.path.join(ROOT, "checks")
LOG = open(os.path.join(OUT, "level_classification_log.txt"), "w", encoding="utf-8")


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.write(s + "\n")


# ---------------------------------------------------------------- 1. the two lines
c4 = pd.read_csv(os.path.join(D_MEASURED, "c4sl_values.csv"), dtype=str)
c4 = c4[c4.value_type == "final C4SL"].copy()
c4["v"] = pd.to_numeric(c4.value)
wide = c4.pivot_table(index="substance", columns="land_use", values="v", aggfunc="first")
say("== 1. C4SL final values by land use (mg/kg), Policy Companion Document p13 ==")
say(wide.to_string())
wide["commercial_is_highest"] = wide["commercial"] >= wide.drop(columns="commercial").max(axis=1)
say("\ncommercial is the highest of the six land uses:", wide.commercial_is_highest.to_dict())

SUB = {"As": ("Arsenic", "A038"), "Pb": ("Lead", "A045"), "BaP": ("Benzo(a)pyrene", "A030")}
LINES = {k: (float(wide.loc[n, "POSpark"]), float(wide.loc[n, "commercial"])) for k, (n, _) in SUB.items()}
for k, (n, _) in SUB.items():
    assert wide.loc[n, "commercial_is_highest"], n
pd.DataFrame([dict(indicator=k, substance=SUB[k][0], det_id=SUB[k][1], lower_line_POSpark=lo, upper_line_commercial=hi,
                   source="DEFRA2014_SP1010_C4SL_Policy_Companion_Document.pdf p13 via 02_实测数据提取/data/c4sl_values.csv")
              for k, (lo, hi) in LINES.items()]).to_csv(os.path.join(OUT, "level_lines.csv"), index=False)
say("\nlines used (lower, upper):", LINES)
FLAG = {"CN": 168.0, "TPH": 1000.0}
say("single-line flags:", FLAG, "(CN: Arup commercial GAC; TPH: WM3 0.1 % waste line)")


def level(v, lo, hi):
    if pd.isna(v): return ""
    return "high" if v >= hi else ("medium" if v >= lo else "low")


ORDER = {"": -1, "low": 0, "medium": 1, "high": 2}
NAME = {v: k for k, v in ORDER.items()}

# ---------------------------------------------------------------- 2. samples per band
p1 = pd.read_csv(os.path.join(D_MEASURED, "phase1_soil_long.csv"), dtype=str)
p1["v"] = pd.to_numeric(p1.value_num, errors="coerce")
p1["lod"] = p1.below_lod.astype(str) == "1"
smp = pd.read_csv(os.path.join(D_MEASURED, "phase1_samples.csv"), dtype=str).set_index("sample_col_index")
hz = pd.read_csv(os.path.join(OUT, "hole_zone.csv"))
smp = smp.join(hz.set_index("hole_id").zone, on="hole_id")
for k, (_, did) in SUB.items():
    d = p1[p1.det_id == did].set_index("sample_col_index")
    smp[k] = pd.Series(np.where(d.lod, d.v / 2, d.v), index=d.index)      # below LOD -> LOD/2
mg = smp[smp.strata == "MG"].copy()
say("\n== 2. Made Ground samples per band ==")
rows = []
for k, (lo, hi) in LINES.items():
    x = mg[k].dropna()
    lv = x.map(lambda v: level(v, lo, hi))
    r = dict(indicator=k, lower=lo, upper=hi, n_tested=len(x), low=int((lv == "low").sum()),
             medium=int((lv == "medium").sum()), high=int((lv == "high").sum()),
             holes_medium=mg.loc[lv[lv == "medium"].index, "hole_id"].nunique(),
             holes_high=mg.loc[lv[lv == "high"].index, "hole_id"].nunique())
    rows.append(r)
sb = pd.DataFrame(rows)
say(sb.to_string(index=False))
sb.to_csv(os.path.join(OUT, "level_sample_bands.csv"), index=False)

# ---------------------------------------------------------------- 3. locations (max over depth)
pts = pd.read_csv(os.path.join(OUT, "mg_points_max.csv"))
for k, (lo, hi) in LINES.items():
    pts["level_" + k] = pts[k].map(lambda v: level(v, lo, hi))
pts["level"] = pts[["level_" + k for k in LINES]].apply(lambda r: NAME[max(ORDER[v] for v in r)], axis=1)
pts["driver"] = pts.apply(lambda r: ";".join(k for k in LINES if r["level_" + k] == r.level and r.level != "low"), axis=1)
pts["CN_ge_168"] = (pts.CN >= FLAG["CN"]).astype(int)
pts["TPH_ge_1000"] = (pts.TPH >= FLAG["TPH"]).astype(int)
pts.to_csv(os.path.join(OUT, "level_points.csv"), index=False)
say("\n== 3. Made Ground locations (max over depth): overall level = highest of As, Pb, BaP ==")
say("locations:", len(pts), pts.level.value_counts().to_dict())
zs = pts.pivot_table(index="zone", columns="level", values="holes", aggfunc="count", fill_value=0)
zs = zs.reindex(columns=["low", "medium", "high"], fill_value=0)
zs["all"] = zs.sum(axis=1)
zs.loc["all"] = zs.sum()
say(zs.to_string())
zs.to_csv(os.path.join(OUT, "level_zone_summary.csv"))
say("\nlevel per substance (locations):")
for k in LINES:
    say("  ", k, pts["level_" + k].value_counts().reindex(["low", "medium", "high"], fill_value=0).to_dict())
say("\nwhich substance sets the level:", pts[pts.level != "low"].groupby(["level", "driver"]).size().to_dict())

say("\n== 4. Single-line flags against the level ==")
for f in ("CN_ge_168", "TPH_ge_1000"):
    say(f, "by level:", pts[pts[f] == 1].level.value_counts().reindex(["low", "medium", "high"], fill_value=0).to_dict(),
        "; by zone among low:", pts[(pts[f] == 1) & (pts.level == "low")].zone.value_counts().to_dict())
    say("   low-level locations with this flag:", "; ".join(pts[(pts[f] == 1) & (pts.level == "low")].holes))
LOG.close()
