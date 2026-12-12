"""Step 3b. One value per 5 m cell for every candidate variable, then the same layers written between 0 and 1.

Which layers exist, where each comes from and how each is written is listed in data_input/layer_catalogue_input.csv.
This script only reads those sources, applies the blank rules below and scales the values.

Blank rules (a cell the source cannot speak for is left empty; nothing is filled in):
  landline_extent           the 2005 map order stops at N 182086 (contents file of the order); cells whose centre lies
                            outside the ordered extent are left empty
  landline_extent_distance  as above, and also where the nearest tank label is farther than the edge of the ordered
                            extent, because a nearer label could lie beyond the edge
  shaft_cells               cells holding pixels of the pump station shaft void (checks/public_lidar_pit_cells.csv):
                            the value is the depth of an open shaft, not a ground level
  not_classified            cells where the plan shows no hatch class ('none'): outside the 1992 site boundary, under
                            solid black areas, or in gaps left by labels (archive_drawings_notes.md 4.4)
Encoding: yes-no -> 0/1; category -> one yes-no column per class ('none' = all columns 0); ordered -> class index
divided by the highest index, classes in the order listed in the catalogue; continuous -> (x - min) / (max - min),
with log10 first where the catalogue says so; min and max come from the cells that hold a value and are stored in the
catalogue. A yes-no layer can also be read from a category column: yes where the printed class starts with one of the
texts listed under 'classes'.
Measured indicators use the min and max already stored in data/encoding_table.csv (step 3a). Measured layers hold the
Phase 1 and Phase 2 locations (data/cells_all.csv); black ashy Made Ground exists for Phase 1 locations only.

Input : data_input/layer_catalogue_input.csv, folder 06 grid, data/archive_public_cells.csv, data/archive_drawings_cells.csv,
        data/bgs_made_ground_points.csv, data/cells_all.csv, data/holes_clean.csv, data/phase2_holes_clean.csv, data/encoding_table.csv
Output: data/layers_cells.csv (raw values), data/layers_cells_encoded.csv (0-1), data/layer_catalogue.csv, checks/07_layers_log.txt
No random numbers. Run: D:/anaconda3/python.exe -X utf8 -I scripts/07_layers.py
"""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import re
from common import ROOT, DATA, CHECKS, D_GRID, ZONES, Log

say = Log("07_layers_log.txt")
LL_EXTENT = (548807.0, 549341.0, 182086.0, 182797.0)      # E min, E max, N min, N max; contents_order_2985207.txt
CI = pd.read_csv(os.path.join(ROOT, "data_input", "layer_catalogue_input.csv"), keep_default_na=False)
G = pd.read_csv(os.path.join(D_GRID, "data", "grid_cells.csv"))
Hc = pd.concat([pd.read_csv(os.path.join(DATA, "holes_clean.csv")).assign(phase="P1"),
                pd.read_csv(os.path.join(DATA, "phase2_holes_clean.csv")).assign(phase="P2")], ignore_index=True)       # holes with a Made Ground sample
Hc = Hc[Hc.cell_id.notna() & (Hc.cell_id != "")]
Cc = pd.read_csv(os.path.join(DATA, "cells_all.csv")).set_index("cell_id")
ENC = pd.read_csv(os.path.join(DATA, "encoding_table.csv")).set_index("variable")
TAB = {"grid": G.set_index("cell_id")}
for key, name in (("public", "archive_public_cells.csv"), ("drawings", "archive_drawings_cells.csv")):
    p = os.path.join(DATA, name)
    if os.path.exists(p):
        TAB[key] = pd.read_csv(p).set_index("cell_id")
    else:
        say("missing table:", name)

# BGS points -> one value per cell (records located to 1 m only; mean where a cell holds two records)
B = pd.read_csv(os.path.join(DATA, "bgs_made_ground_points.csv"))
Bk = B[(B.precision == "± METRE") & B.cell_id.notna() & B.mg_thickness_m.notna() & B.investigation.str.startswith("Balfour Beatty")]
TAB["bgs"] = Bk.groupby("cell_id")[["mg_thickness_m"]].mean().round(2)
say("BGS records used: %d of %d (Balfour Beatty 1991-92, located to 1 m, on a cell, thickness logged); cells: %d; cells with two records: %d"
    % (len(Bk), len(B), len(TAB["bgs"]), int((Bk.groupby("cell_id").size() > 1).sum())))

# derived coverage layers
e, n = G.easting.to_numpy(), G.northing.to_numpy()
d = np.sqrt((e[:, None] - Hc.easting.to_numpy()[None, :]) ** 2 + (n[:, None] - Hc.northing.to_numpy()[None, :]) ** 2).min(axis=1)
DER = pd.DataFrame({"has_mg_hole": np.where(G.cell_id.isin(Cc.index), "yes", "no"), "dist_mg_hole_m": d.round(2)}, index=G.cell_id)

# blank rules
inside = (e >= LL_EXTENT[0]) & (e <= LL_EXTENT[1]) & (n >= LL_EXTENT[2]) & (n <= LL_EXTENT[3])
edge = np.minimum.reduce([e - LL_EXTENT[0], LL_EXTENT[1] - e, n - LL_EXTENT[2], LL_EXTENT[3] - n])
shaft = G.cell_id.isin(pd.read_csv(os.path.join(CHECKS, "public_lidar_pit_cells.csv")).cell_id).to_numpy()


def yesno(s):
    s = pd.Series(s)
    if s.dtype == object or pd.api.types.is_string_dtype(s):
        t = s.astype(str).str.strip().str.lower()
        known = t.isin(["yes", "no"])
        if known.any():
            return pd.Series(np.where(t == "yes", 1.0, np.where(t == "no", 0.0, np.nan)), index=s.index)
        return s.notna().astype(float)                      # a name marks yes (grid structure column)
    return s.astype(float)


RAW = G[["cell_id", "row", "col", "easting", "northing"]].copy()
N01 = G[["cell_id"]].copy()
OUT = []
for _, q in CI.iterrows():
    if q.table == "derived":
        s = DER[q.layer]
    elif q.table == "measured":
        s = Cc[q.column]
    elif q.table in TAB:
        s = TAB[q.table][q.column]
    else:
        say("skipped (table missing):", q.layer)
        continue
    s = s.reindex(G.cell_id)
    s.index = G.index
    reason = ""
    if q.blank_rule == "landline_extent":
        s = s.where(inside)
        reason = "outside the 2005 map order: %d cells" % int((~inside).sum())
    elif q.blank_rule == "landline_extent_distance":
        num = pd.to_numeric(s, errors="coerce")
        ok = inside & (num.to_numpy() <= edge)
        s = num.where(ok)
        reason = "outside the 2005 map order: %d cells; nearest label farther than the edge of the order: %d cells" % (int((~inside).sum()), int((inside & ~ok).sum()))
    elif q.blank_rule == "shaft_cells":
        s = pd.to_numeric(s, errors="coerce").where(~shaft)
        reason = "cells holding pixels of the pump station shaft void: %d" % int(shaft.sum())
    elif q.table in ("measured", "bgs"):
        reason = "no record in the cell"
    elif q.blank_rule == "not_classified":
        s = s.where(s != "none")
        reason = "no hatch class on the plan (outside the 1992 site boundary, under solid black areas, or gaps left by labels): %d cells" % int(s.isna().sum())
    lo = hi = np.nan
    cols = q.layer + "_n"
    listed = [c for c in q.classes.split(";") if c]
    if q.kind == "category":
        RAW[q.layer] = s
        cls = ZONES if q.layer == "zone" else [c for c in pd.unique(s.dropna()) if c != "none"]
        cls = sorted(cls) if q.layer != "zone" else cls
        names = ["%s_%s" % (q.layer, re.sub(r"[^0-9a-z]+", "_", c.lower()).strip("_")) for c in cls]
        for c, nm in zip(cls, names):
            N01[nm] = (s == c).astype(int)
        cols = ";".join(names)
        has = s.notna()
    elif q.kind == "yes-no" and listed:
        v = s.astype(str).map(lambda t: float(any(t.startswith(c) for c in listed))).where(s.notna())
        RAW[q.layer] = v
        N01[q.layer + "_n"] = v
        has = v.notna()
    elif q.kind == "ordered" and listed:
        if pd.api.types.is_numeric_dtype(s):
            listed = [float(c) for c in listed]
        v = s.map({c: i for i, c in enumerate(listed)})
        assert s.dropna().isin(listed).all(), (q.layer, set(s.dropna()) - set(listed))
        RAW[q.layer] = s
        lo, hi = 0.0, float(len(listed) - 1)
        N01[q.layer + "_n"] = (v / hi).round(4)
        has = s.notna()
    elif q.kind == "yes-no":
        v = yesno(s) if q.table != "measured" else s.astype(float)
        if q.blank_rule:
            v = v.where(s.notna())
        RAW[q.layer] = v
        N01[q.layer + "_n"] = v
        has = v.notna()
    else:
        v = pd.to_numeric(s, errors="coerce")
        RAW[q.layer] = v
        has = v.notna()
        if q.encoding == "stored":
            lo, hi = float(ENC.loc[q.column, "scale_min"]), float(ENC.loc[q.column, "scale_max"])
            N01[q.layer + "_n"] = ((np.log10(v) - np.log10(lo)) / (np.log10(hi) - np.log10(lo))).round(4)
        elif q.encoding == "index/2":
            lo, hi = 0.0, 2.0
            N01[q.layer + "_n"] = (v / 2).round(2)
        elif q.encoding == "log10 min-max":
            lo, hi = float(v.min()), float(v.max())
            N01[q.layer + "_n"] = ((np.log10(v) - np.log10(lo)) / (np.log10(hi) - np.log10(lo))).round(4)
        else:
            lo, hi = float(v.min()), float(v.max())
            N01[q.layer + "_n"] = ((v - lo) / (hi - lo)).round(4)
    hv = RAW.set_index("cell_id")[q.layer].reindex(Hc.cell_id)
    r = q.to_dict()
    r.update(cells_with_value=int(has.sum()), cells_empty=int((~has).sum()), empty_because=reason if (~has).any() else "",
             cells_yes=int((RAW[q.layer] == 1).sum()) if q.kind == "yes-no" else "",
             cells_by_class="; ".join("%s=%d" % (k, n) for k, n in RAW[q.layer].value_counts().items()) if RAW[q.layer].dtype == object else "",
             distinct_values=int(RAW[q.layer].nunique()), scale_min=lo, scale_max=hi, encoded_columns=cols,
             holes_with_value=int(hv.notna().sum()), distinct_values_at_holes=int(hv.nunique()))
    OUT.append(r)

RAW.to_csv(os.path.join(DATA, "layers_cells.csv"), index=False)
N01.to_csv(os.path.join(DATA, "layers_cells_encoded.csv"), index=False)
C = pd.DataFrame(OUT).drop(columns=["table", "column"])
C.to_csv(os.path.join(DATA, "layer_catalogue.csv"), index=False)
num = N01.drop(columns="cell_id")
say("cells:", len(RAW), "; layers:", len(C), "; encoded columns:", num.shape[1])
say("range check, encoded: min", float(num.min().min()), "max", float(num.max().max()))
say("\n" + C[["layer", "kind", "encoding", "status", "cells_with_value", "cells_empty", "cells_yes", "distinct_values", "scale_min", "scale_max",
              "holes_with_value", "distinct_values_at_holes"]].to_string(index=False))
say("\nempty cells, by layer:")
for _, r in C[C.cells_empty > 0].iterrows():
    say("  %s: %d - %s" % (r.layer, r.cells_empty, r.empty_because))
