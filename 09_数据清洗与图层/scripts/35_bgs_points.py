"""35  BGS borehole / trial-pit records -> point table on the grid (no interpolation).

Input : 04_BGS钻孔核对/data/bgs_holes.csv  (55 records read from BGS scans in folder 04; coordinates,
        precision and made-ground thickness are copied as they stand in that file)
Rule  : keep a record if its point lies inside the bounding box of the grid (outer cell edges). cell_id is the 5 m
        cell that contains the point; it is left empty when the point lies in the bounding box but on no cell.
        A point exactly on a shared cell edge goes to the cell to its east / north.
        mg_thickness_m is the value of the source file; empty where no made-ground thickness is recorded there.
Output: data/bgs_made_ground_points.csv, checks/public_bgs_points_excluded.csv, checks/public_bgs_points_summary.txt,
        checks/public_bgs_points.png, checks/public_bgs_points_log.txt

Run: D:/anaconda3/python.exe -X utf8 -I scripts/35_bgs_points.py
"""
import importlib.util
import os

import numpy as np
import pandas as pd

_s = importlib.util.spec_from_file_location("public_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "public_lib.py"))
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)

log = L.Log("public_bgs_points_log.txt")
for p in (L.BGS_HOLES, L.GRID_CSV, L.HOLES_CSV):
    log.input(p)

b = pd.read_csv(L.BGS_HOLES, dtype={"bgs_id": str, "mg_thickness_printed": str, "E_printed": str, "N_printed": str},
                keep_default_na=False, na_values={"easting": [""], "northing": [""], "mg_thickness_m": [""],
                                                  "mg_top_m": [""], "mg_base_m": [""], "ground_level_mOD": [""],
                                                  "final_depth_m": [""], "mg_base_level_mOD": [""]})
log("records in source:", len(b), "| with coordinates:", int(b.easting.notna().sum()),
    "| with mg_thickness_m:", int(b.mg_thickness_m.notna().sum()))
log("precision values (verbatim):", b.precision.value_counts().to_dict())
log("made_ground_logged values (verbatim):", b.made_ground_logged.value_counts().to_dict())

g, origin = L.load_grid()
gb = L.grid_bbox(g)
cell_of = L.cell_lookup(g, origin)
zone_of = dict(zip(g.cell_id, g.zone))
inbox = (b.easting >= gb[0]) & (b.easting < gb[2]) & (b.northing >= gb[1]) & (b.northing < gb[3])
b["cell_id"] = [cell_of(e, n) if ok else "" for e, n, ok in zip(b.easting, b.northing, inbox)]
b["cell_zone"] = b.cell_id.map(zone_of).fillna("")
# distance to the nearest cell centre, to show how far off-grid the points without a cell are
gx, gy = g.easting.values, g.northing.values
b["dist_to_nearest_cell_centre_m"] = [round(float(np.hypot(gx - e, gy - n).min()), 2) for e, n in zip(b.easting, b.northing)]

keep = b[inbox].copy()
n_same = keep[keep.cell_id != ""].groupby("cell_id").bgs_id.transform("count")
keep["n_records_in_cell"] = n_same.reindex(keep.index).fillna(0).astype(int)
cols = ["bgs_id", "reference", "name", "canonical_id", "investigation", "arup_phase", "easting", "northing", "precision",
        "ground_level_mOD", "final_depth_m", "made_ground_logged", "mg_top_m", "mg_base_m", "mg_thickness_m",
        "mg_thickness_printed", "cell_id", "cell_zone", "n_records_in_cell", "dist_to_nearest_cell_centre_m"]
out = os.path.join(L.DATA, "bgs_made_ground_points.csv")
keep[cols].to_csv(out, index=False, encoding="utf-8-sig")
out_ex = os.path.join(L.CHECKS, "public_bgs_points_excluded.csv")
b[~inbox][["bgs_id", "reference", "name", "investigation", "easting", "northing", "precision", "mg_thickness_m",
           "dist_to_nearest_cell_centre_m"]].to_csv(out_ex, index=False, encoding="utf-8-sig")

on = keep[keep.cell_id != ""]
S = [f"source: {L.rel(L.BGS_HOLES)} ({len(b)} records)",
     f"grid bbox (outer cell edges): E {gb[0]:.0f}-{gb[2]:.0f}, N {gb[1]:.0f}-{gb[3]:.0f}",
     f"records inside the grid bbox: {len(keep)}; outside: {int((~inbox).sum())} (checks/public_bgs_points_excluded.csv)",
     f"  of those inside: on a grid cell {len(on)}; in the bbox but on no cell {int((keep.cell_id == '').sum())}",
     f"  with mg_thickness_m: {int(keep.mg_thickness_m.notna().sum())} inside the bbox, {int(on.mg_thickness_m.notna().sum())} on a cell",
     f"  distinct cells holding at least one record: {on.cell_id.nunique()}; cells holding more than one: "
     f"{int((on.groupby('cell_id').size() > 1).sum())}",
     "",
     "by investigation (records in bbox / on a cell / on a cell with mg thickness; precision):"]
for inv, grp in keep.groupby("investigation", sort=True):
    o = grp[grp.cell_id != ""]
    S.append(f"  {inv}: {len(grp)} / {len(o)} / {int(o.mg_thickness_m.notna().sum())}; "
             + ", ".join(f"{k} x{v}" for k, v in grp.precision.value_counts().items()))
S.append("")
v = on.mg_thickness_m.dropna()
S.append(f"mg_thickness_m, records on a cell (n={len(v)}): min {v.min():.2f}, median {v.median():.2f}, max {v.max():.2f} m")
for z in sorted(on.cell_zone.unique()):
    vz = on.mg_thickness_m[on.cell_zone == z].dropna()
    S.append(f"  {z}: n={len(vz)}" + (f", min {vz.min():.2f}, median {vz.median():.2f}, max {vz.max():.2f} m" if len(vz) else ""))
p1 = on[on.precision.str.contains("10")]
S.append(f"records on a cell with precision '± 10 METRES' (cell assignment not reliable at 5 m): {len(p1)} "
         f"({', '.join(p1.name)})")
dup = keep[keep.duplicated(["easting", "northing"], keep=False)].sort_values(["easting", "northing"])
S.append(f"records sharing identical coordinates: {len(dup)} ("
         + "; ".join(f"{n} @ {e:.0f},{nn:.0f}" for n, e, nn in zip(dup.name, dup.easting, dup.northing)) + ")")
multi = on[on.n_records_in_cell > 1].sort_values("cell_id")
S.append("cells with more than one record: " + "; ".join(
    f"{c}: " + ", ".join(f"{n} ({t if pd.notna(t) else 'no thickness'})" for n, t in zip(grp.canonical_id, grp.mg_thickness_m))
    for c, grp in multi.groupby("cell_id")))
out_sum = os.path.join(L.CHECKS, "public_bgs_points_summary.txt")
open(out_sum, "w", encoding="utf-8", newline="\n").write("\n".join(S) + "\n")
for s in S:
    log(s)


def overlay(ax):
    k = keep[keep.mg_thickness_m.notna()]
    sc = ax.scatter(k.easting, k.northing, c=k.mg_thickness_m, cmap="plasma", s=34, edgecolors="black", linewidths=0.6, zorder=5)
    ax.figure.colorbar(sc, ax=ax, shrink=0.6, label="made-ground thickness as recorded (m)")
    n = keep[keep.mg_thickness_m.isna()]
    ax.plot(n.easting, n.northing, "s", ms=6, mfc="none", mec="blue", mew=1.0, ls="none", zorder=5)
    ex = b[~inbox]
    ax.plot(ex.easting, ex.northing, "x", ms=6, color="blue", ls="none", zorder=5)
    for _, r in keep.iterrows():
        ax.annotate(str(r.canonical_id).replace("CHANNEL TUNNEL RAIL LINK ", "CTRL ").replace("CHEQUERS LANE ", "CL ")
                    .replace("PIKE LANE SITE - DAGENHAM DOCK ", "PL "), (r.easting, r.northing), fontsize=5,
                    xytext=(3, 3), textcoords="offset points", zorder=6)


p = L.quicklook(g, origin, np.full(len(g), "cell"),
                "35  BGS records inside the grid bbox: filled = made-ground thickness recorded (m),\n"
                "blue square = no thickness recorded, blue x = outside the bbox (excluded)",
                "public_bgs_points.png", kind="class", classes=["cell"], overlay=overlay)
for o in (out, out_ex, out_sum, p):
    log.output(o)
