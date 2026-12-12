"""36  Merge the per-source parts of 31–33 into data/archive_public_cells.csv and write one summary table.

Input : checks/public_part_landfill.csv (31), checks/public_part_lidar.csv (32), checks/public_part_landline.csv (33)
Output: data/archive_public_cells.csv   cell_id + one column per layer, raw values (no normalisation, no one-hot)
        checks/public_layer_summary.csv  per layer: type, source, n, blanks, min / median / max or class counts
        checks/public_assemble_log.txt

Columns of the parts that are bookkeeping rather than layers (ea_hld_ref, lidar_n_valid_px,
ll2005_nearest_tank_label_id) stay in the part files and are not copied.

Run after 31, 32, 33:  D:/anaconda3/python.exe -X utf8 -I scripts/36_assemble_public.py
"""
import importlib.util
import os

import pandas as pd

_s = importlib.util.spec_from_file_location("public_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "public_lib.py"))
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)

LAYERS = [  # column, type, part file, source file, definition
    ("ea_hld_dagenham_dock", "yes-no", "public_part_landfill.csv", L.LANDFILL,
     "cell centre inside EA historic landfill polygon hld_ref EAHLD11427, site_name 'Dagenham Dock'"),
    ("ea_hld_any", "yes-no", "public_part_landfill.csv", L.LANDFILL,
     "cell centre inside any of the 6 EA historic landfill polygons in the file"),
    ("ea_hld_dagenham_dock_dist_m", "continuous", "public_part_landfill.csv", L.LANDFILL,
     "distance from cell centre to polygon EAHLD11427 (0 inside), m"),
    ("lidar_dtm_mean_mOD", "continuous", "public_part_lidar.csv", L.LIDAR,
     "mean of the 25 one-metre DTM pixels in the cell, mOD"),
    ("lidar_dtm_range_m", "continuous", "public_part_lidar.csv", L.LIDAR,
     "max - min of the 25 one-metre DTM pixels in the cell, m"),
    ("ll2005_dist_tank_label_m", "continuous", "public_part_landline.csv", L.GPKG,
     "distance from cell centre to the nearest Land-Line 2005 label with text 'Tank' or 'Tanks' (anchor point), m"),
    ("ll2005_in_tank_ring", "yes-no", "public_part_landline.csv", L.GPKG,
     "cell centre inside a closed line ring that encloses a 'Tank' label (6 rings)"),
]
log = L.Log("public_assemble_log.txt")
g, _ = L.load_grid()
out = g[["cell_id"]].copy()
parts = {}
for f in sorted({l[2] for l in LAYERS}):
    p = os.path.join(L.CHECKS, f)
    log.input(p)
    d = pd.read_csv(p, keep_default_na=False, na_values=[""])
    assert list(d.cell_id) == list(g.cell_id), f + ": cell order differs from grid_cells.csv"
    parts[f] = d
rows = []
for col, typ, f, src, definition in LAYERS:
    out[col] = parts[f][col].values
    v = out[col]
    r = {"layer": col, "type": typ, "source_file": L.rel(src), "definition": definition, "cells": len(v),
         "blank": int(v.isna().sum())}
    if typ == "yes-no":
        assert set(v.dropna()) <= {"yes", "no"}
        r.update({"yes": int((v == "yes").sum()), "no": int((v == "no").sum()),
                  "yes_by_zone": "; ".join(f"{z}={int(((v == 'yes') & (g.zone == z)).sum())}" for z in sorted(g.zone.unique()))})
    else:
        r.update({"min": round(float(v.min()), 3), "median": round(float(v.median()), 3), "max": round(float(v.max()), 3),
                  "median_by_zone": "; ".join(f"{z}={v[g.zone == z].median():.2f}" for z in sorted(g.zone.unique()))})
    rows.append(r)
assert out.cell_id.is_unique and len(out) == len(g)
o1 = os.path.join(L.DATA, "archive_public_cells.csv")
out.to_csv(o1, index=False, encoding="utf-8")
summ = pd.DataFrame(rows)
for c in ("yes", "no"):
    summ[c] = [("" if pd.isna(x) else str(int(x))) for x in summ[c]]
o2 = os.path.join(L.CHECKS, "public_layer_summary.csv")
summ.to_csv(o2, index=False, encoding="utf-8-sig")
log("rows:", len(out), "| columns:", ", ".join(out.columns))
for r in rows:
    log(" ", {k: v for k, v in r.items() if k not in ("definition", "source_file") and not (isinstance(v, float) and pd.isna(v))})
log.output(o1)
log.output(o2)
