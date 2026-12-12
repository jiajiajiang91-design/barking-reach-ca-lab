"""33  OS Land-Line.Plus (Digimap, version May 2005) -> inventory and the layers its text labels support.

Input : 06_前期场地分析/GIS数据/Download_Barking+Reach+OS_2985207/landline-historic_6402560/landline-historic_6402560.gpkg
        GeoPackage read with sqlite3; geometry blobs decoded in public_lib.gpkg_geom (GeoPackage header + WKB).
        All three feature tables are registered with srs_id 27700 (British National Grid); no conversion.

What the file gives: lines and points carry a numeric feat_code and no description; names carry the label text.
The package holds no table that describes the codes, so no layer is named after a code.

Layers (from the labels):
  ll2005_dist_tank_label_m   continuous  distance from the cell centre to the nearest label whose text is exactly
                                         'Tank' or 'Tanks' (label anchor point as stored)
  ll2005_in_tank_ring        yes/no      cell centre inside a closed line ring that encloses a 'Tank' label
                                         (for each 'Tank' label: the smallest closed LineString containing it)
Kept apart, NOT a layer (meaning of the code not given by the file):
  checks/public_landline_dist_fc0001_unverified.csv   distance from the cell centre to the nearest line with
                                         feat_code 0001, the code of every ring found around a 'Tank' label

Output: checks/public_landline_tables.csv, checks/public_landline_feature_codes.csv,
        checks/public_landline_labels.csv, checks/public_landline_tank_labels.csv,
        checks/public_part_landline.csv, checks/public_landline_dist_fc0001_unverified.csv,
        checks/public_landline_summary.txt, checks/public_landline_dist_tank_label.png,
        checks/public_landline_in_tank_ring.png, checks/public_landline_inventory.png, checks/public_landline_log.txt

Run: D:/anaconda3/python.exe -X utf8 -I scripts/33_landline.py
"""
import importlib.util
import os
import re
import sqlite3

import numpy as np
import pandas as pd

_s = importlib.util.spec_from_file_location("public_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "public_lib.py"))
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)

TANK_TEXT = ("Tank", "Tanks")
NEAR = 5.0          # m; a label is listed as an example for a code if its nearest line/point of that table is within NEAR
log = L.Log("public_landline_log.txt")
for p in (L.GPKG, L.GRID_CSV, L.HOLES_CSV):
    log.input(p)

con = sqlite3.connect("file:" + L.GPKG.replace("\\", "/") + "?mode=ro", uri=True)
cur = con.cursor()

# ---------------------------------------------------------------- tables
contents = cur.execute("select table_name, data_type, min_x, min_y, max_x, max_y, srs_id from gpkg_contents order by table_name").fetchall()
geomcols = {r[0]: r[1:] for r in cur.execute("select table_name, column_name, geometry_type_name, srs_id from gpkg_geometry_columns")}
all_tabs = [r[0] for r in cur.execute("select name from sqlite_master where type='table' order by name")]
log("all sqlite tables:", ", ".join(all_tabs))
desc_like = [t for t in all_tabs if not t.startswith(("gpkg_", "rtree_", "sqlite_")) and t not in geomcols]
log("tables other than the three feature tables, gpkg_*, rtree_*, sqlite_*:", desc_like if desc_like else "none",
    "-> the package has no code description table")
T = {}
rows = []
for tn, dt, mnx, mny, mxx, mxy, srs in contents:
    cols = [r[1] for r in cur.execute(f'pragma table_info("{tn}")')]
    df = pd.DataFrame(cur.execute(f'select * from "{tn}" order by id').fetchall(), columns=cols)
    dec = [L.gpkg_geom(b) for b in df.geom]
    df["blob_srs"] = [d[0] for d in dec]
    df["wkb_type"] = [d[1] for d in dec]
    df["xy"] = [d[2] for d in dec]
    df = df.drop(columns=["geom"])
    T[tn] = df
    rows.append({"table": tn, "data_type": dt, "rows": len(df), "columns": " ".join(cols),
                 "geometry_column": geomcols[tn][0], "geometry_type_registered": geomcols[tn][1],
                 "wkb_types_found": ";".join(f"{k}:{v}" for k, v in df.wkb_type.value_counts().sort_index().items()),
                 "srs_id_registered": srs, "srs_id_in_blobs": ";".join(str(v) for v in sorted(df.blob_srs.unique())),
                 "contents_min_x": mnx, "contents_min_y": mny, "contents_max_x": mxx, "contents_max_y": mxy,
                 "coords_min_x": min(a[:, 0].min() for a in df.xy), "coords_min_y": min(a[:, 1].min() for a in df.xy),
                 "coords_max_x": max(a[:, 0].max() for a in df.xy), "coords_max_y": max(a[:, 1].max() for a in df.xy)})
    assert set(df.blob_srs) == {27700} and srs == 27700
con.close()
out_tab = os.path.join(L.CHECKS, "public_landline_tables.csv")
pd.DataFrame(rows).to_csv(out_tab, index=False, encoding="utf-8-sig")
lines, points, names = T["landline_line_2005"], T["landline_point_2005"], T["landline_name_2005"]
log("rows: lines", len(lines), "| points", len(points), "| names", len(names))

# extent of the Digimap order, as printed in contents_order_2985207.txt for the Land-Line folder
CONTENTS = os.path.join(L.DIGIMAP, "contents_order_2985207.txt")
log.input(CONTENTS)
blk = [b for b in open(CONTENTS, encoding="utf-8", errors="replace").read().split("Folder:") if b.strip().startswith("landline-historic_6402560")]
assert len(blk) == 1
m = re.search(r"Extent:\s+([\d.]+),\s*([\d.]+)\s+-\s+([\d.]+),\s*([\d.]+)", blk[0])
ORD = tuple(float(v) for v in m.groups())             # E min, N min, E max, N max
log("ordered extent printed in the contents file: E %.1f-%.1f, N %.1f-%.1f" % (ORD[0], ORD[2], ORD[1], ORD[3]),
    "| Product:", re.search(r"Product:\s+(.+)", blk[0]).group(1).strip(),
    "| Version:", re.search(r"Version:\s+(.+)", blk[0]).group(1).strip(),
    "| Last Amended:", re.search(r"Last Amended:\s+(.+)", blk[0]).group(1).strip())

g, origin = L.load_grid()
gb = L.grid_bbox(g)
cell_of = L.cell_lookup(g, origin)
gx, gy = g.easting.values, g.northing.values

# ---------------------------------------------------------------- labels
names["e"] = [a[0, 0] for a in names.xy]
names["n"] = [a[0, 1] for a in names.xy]
lines["closed"] = [bool(len(a) >= 4 and (a[0] == a[-1]).all()) for a in lines.xy]
lines["length_m"] = [float(np.sum(np.hypot(*np.diff(a, axis=0).T))) for a in lines.xy]
lines["area_m2"] = [L.ring_area(a) if c else np.nan for a, c in zip(lines.xy, lines.closed)]
points["e"] = [a[0, 0] for a in points.xy]
points["n"] = [a[0, 1] for a in points.xy]



def date_span(v):
    """Earliest..latest of YYMMDD strings, reading yy >= 50 as 19yy and yy < 50 as 20yy (my reading, not in the file)."""
    k = sorted(v, key=lambda t: ("19" if int(t[:2]) >= 50 else "20") + t)
    return f"{k[0]}..{k[-1]}"


lab_rows = []
for _, r in names.iterrows():
    d = np.array([L.dist_to_segments(np.array([r.e]), np.array([r.n]), [a])[0] for a in lines.xy])
    k = int(np.argmin(d))
    dp = np.hypot(points.e.values - r.e, points.n.values - r.n)
    kp = int(np.argmin(dp))
    enc = [i for i in np.where(lines.closed.values)[0]
           if L.points_in_rings(np.array([r.e]), np.array([r.n]), [lines.xy.iloc[i]])[0]]
    enc = sorted(enc, key=lambda i: lines.area_m2.iloc[i])
    lab_rows.append({
        "name_table_id": r.id, "text": r.text, "text_code": r.text_code, "easting": r.e, "northing": r.n,
        "orient": r.orient, "text_ht": r.text_ht, "text_ht_ground": r.text_ht_ground, "dig_postn": r.dig_postn,
        "font": r.font, "chg_type": r.chg_type, "tile_ref": r.tile_ref,
        "in_grid_bbox": "yes" if (gb[0] <= r.e < gb[2] and gb[1] <= r.n < gb[3]) else "no",
        "cell_id": cell_of(r.e, r.n),
        "nearest_line_id": int(lines.id.iloc[k]), "nearest_line_feat_code": lines.feat_code.iloc[k],
        "nearest_line_dist_m": round(float(d[k]), 2),
        "nearest_point_id": int(points.id.iloc[kp]), "nearest_point_feat_code": points.feat_code.iloc[kp],
        "nearest_point_dist_m": round(float(dp[kp]), 2),
        "enclosing_closed_lines(id:feat_code:area_m2)": ";".join(
            f"{int(lines.id.iloc[i])}:{lines.feat_code.iloc[i]}:{lines.area_m2.iloc[i]:.0f}" for i in enc),
        "_enc": enc})
labels = pd.DataFrame(lab_rows)
out_lab = os.path.join(L.CHECKS, "public_landline_labels.csv")
labels.drop(columns="_enc").sort_values(["text", "name_table_id"]).to_csv(out_lab, index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- feature codes with counts and example labels
fc_rows = []
for fc, grp in lines.groupby("feat_code"):
    near = labels[(labels.nearest_line_feat_code == fc) & (labels.nearest_line_dist_m <= NEAR)]
    encl = labels[[any(lines.feat_code.iloc[i] == fc for i in e) for e in labels._enc]]
    fc_rows.append({"table": "landline_line_2005", "code_column": "feat_code", "code": fc, "count": len(grp),
                    "closed_rings": int(grp.closed.sum()), "total_length_m": round(grp.length_m.sum(), 1),
                    "vertices": int(sum(len(a) for a in grp.xy)),
                    "chg_date_earliest..latest(YYMMDD; yy>=50 read as 19yy)": date_span(grp.chg_date),
                    f"labels_whose_nearest_line_is_this_code_within_{NEAR:g}m":
                        "; ".join(f"{t} x{n}" for t, n in near.text.value_counts().sort_index().items()),
                    "labels_enclosed_by_a_closed_ring_of_this_code":
                        "; ".join(f"{t} x{n}" for t, n in encl.text.value_counts().sort_index().items())})
for fc, grp in points.groupby("feat_code"):
    near = labels[(labels.nearest_point_feat_code == fc) & (labels.nearest_point_dist_m <= NEAR)]
    fc_rows.append({"table": "landline_point_2005", "code_column": "feat_code", "code": fc, "count": len(grp),
                    "chg_date_earliest..latest(YYMMDD; yy>=50 read as 19yy)": date_span(grp.chg_date),
                    f"labels_whose_nearest_point_is_this_code_within_{NEAR:g}m":
                        "; ".join(f"{t} x{n}" for t, n in near.text.value_counts().sort_index().items())})
for tc, grp in names.groupby("text_code"):
    fc_rows.append({"table": "landline_name_2005", "code_column": "text_code", "code": tc, "count": len(grp),
                    "label_texts_with_this_text_code": "; ".join(f"{t} x{n}" for t, n in grp.text.value_counts().sort_index().items())})
codes = pd.DataFrame(fc_rows)
for c in ("closed_rings", "vertices"):
    codes[c] = [("" if pd.isna(v) else str(int(v))) for v in codes[c]]
out_codes = os.path.join(L.CHECKS, "public_landline_feature_codes.csv")
codes.to_csv(out_codes, index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- tank labels and rings
tank = labels[labels.text.isin(TANK_TEXT)].copy()
ring_idx = []
trows = []
for _, r in tank.iterrows():
    row = {"name_table_id": r.name_table_id, "text": r.text, "easting": r.easting, "northing": r.northing,
           "in_grid_bbox": r.in_grid_bbox, "cell_id": r.cell_id,
           "nearest_line_feat_code": r.nearest_line_feat_code, "nearest_line_dist_m": r.nearest_line_dist_m}
    if r.text == "Tank" and r._enc:
        i = r._enc[0]                                   # smallest closed ring containing the label
        a = lines.xy.iloc[i]
        cx, cy = a[:-1, 0].mean(), a[:-1, 1].mean()
        rad = np.hypot(a[:-1, 0] - cx, a[:-1, 1] - cy)
        row.update({"ring_line_id": int(lines.id.iloc[i]), "ring_feat_code": lines.feat_code.iloc[i],
                    "ring_vertices": len(a), "ring_area_m2": round(lines.area_m2.iloc[i], 1),
                    "ring_chg_date": lines.chg_date.iloc[i],
                    "ring_vertex_mean_e": round(cx, 2), "ring_vertex_mean_n": round(cy, 2),
                    "ring_radius_min_m": round(rad.min(), 2), "ring_radius_max_m": round(rad.max(), 2),
                    "label_offset_from_ring_centre_m": round(float(np.hypot(r.easting - cx, r.northing - cy)), 2),
                    "used_for_ll2005_in_tank_ring": "yes"})
        ring_idx.append(i)
    else:
        row.update({"used_for_ll2005_in_tank_ring": "no",
                    "reason": "plural label: which outlines it names is not given" if r.text == "Tanks"
                    else "no closed LineString contains the label point"})
    trows.append(row)
tanks = pd.DataFrame(trows).sort_values(["text", "name_table_id"])
out_tank = os.path.join(L.CHECKS, "public_landline_tank_labels.csv")
tanks.to_csv(out_tank, index=False, encoding="utf-8-sig")
assert len(set(ring_idx)) == len(ring_idx), "two labels share one ring"

# ---------------------------------------------------------------- layers
dl = np.full(len(g), np.inf)
which = np.zeros(len(g), int)
for _, r in tank.iterrows():
    d = np.hypot(gx - r.easting, gy - r.northing)
    which = np.where(d < dl, r.name_table_id, which)
    dl = np.minimum(dl, d)
in_ring = np.zeros(len(g), bool)
for i in ring_idx:
    in_ring |= L.points_in_rings(gx, gy, [lines.xy.iloc[i]])
part = pd.DataFrame({"cell_id": g.cell_id, "ll2005_dist_tank_label_m": np.round(dl, 2),
                     "ll2005_in_tank_ring": np.where(in_ring, "yes", "no"),
                     "ll2005_nearest_tank_label_id": which})
out_part = os.path.join(L.CHECKS, "public_part_landline.csv")
part.to_csv(out_part, index=False, encoding="utf-8")

fc1 = lines[lines.feat_code == "0001"]
d1 = L.dist_to_segments(gx, gy, list(fc1.xy))
unv = pd.DataFrame({"cell_id": g.cell_id, "dist_to_nearest_feat_code_0001_line_m": np.round(d1, 2)})
out_unv = os.path.join(L.CHECKS, "public_landline_dist_fc0001_unverified.csv")
unv.to_csv(out_unv, index=False, encoding="utf-8")

# ---------------------------------------------------------------- summary
S = [f"source: {L.rel(L.GPKG)}",
     f"tables: landline_line_2005 {len(lines)} LineStrings, landline_point_2005 {len(points)} Points, "
     f"landline_name_2005 {len(names)} Points with text; srs_id 27700 in gpkg_contents and in every geometry blob",
     "code description table in the package: none",
     "",
     "line feat_code counts: " + ", ".join(f"{k}={v}" for k, v in lines.feat_code.value_counts().items()),
     "point feat_code counts: " + ", ".join(f"{k}={v}" for k, v in points.feat_code.value_counts().items()),
     "name text_code counts: " + ", ".join(f"{k}={v}" for k, v in names.text_code.value_counts().items()),
     "label texts (count): " + ", ".join(f"'{k}' x{v}" for k, v in names.text.value_counts().sort_index().items()),
     f"chg_date (YYMMDD strings; yy >= 50 read as 19yy, which is my reading and not in the file): lines {date_span(lines.chg_date)}, "
     f"points {date_span(points.chg_date)}; names carry no chg_date",
     "",
     f"tank labels: {int((tank.text == 'Tank').sum())} x 'Tank', {int((tank.text == 'Tanks').sum())} x 'Tanks'; "
     f"inside the grid bbox: {int((tank.in_grid_bbox == 'yes').sum())}; on a grid cell: {int((tank.cell_id != '').sum())}",
     f"'Tank' labels inside a closed ring: {len(ring_idx)} of {int((tank.text == 'Tank').sum())}; ring feat_codes: "
     + ", ".join(sorted(set(lines.feat_code.iloc[ring_idx]))) + "; ring areas "
     + ", ".join(f"{lines.area_m2.iloc[i]:.0f}" for i in ring_idx) + " m2",
     "label anchor to ring centre (the 'Tank' labels with a ring): "
     + ", ".join(f"{v:.1f}" for v in tanks.label_offset_from_ring_centre_m.dropna()) + " m",
     ""]
v = part.ll2005_dist_tank_label_m
S.append(f"ll2005_dist_tank_label_m: min {v.min():.2f}, median {v.median():.2f}, max {v.max():.2f} m; n={len(v)}, blank=0; "
         f"cells within 10 m: {int((v <= 10).sum())}, within 25 m: {int((v <= 25).sum())}, within 50 m: {int((v <= 50).sum())}")
S.append("  by zone (median): " + ", ".join(f"{z}={v[g.zone == z].median():.1f}" for z in sorted(g.zone.unique())))
S.append("  cells per nearest label id: " + ", ".join(
    f"{int(k)} ('{names.text[names.id == k].iloc[0]}')={n}" for k, n in part.ll2005_nearest_tank_label_id.value_counts().sort_index().items()))
S.append("ll2005_in_tank_ring: " + ", ".join(f"{k}={n}" for k, n in part.ll2005_in_tank_ring.value_counts().sort_index().items())
         + f" (of {len(part)} cells)")
S.append("  by zone (yes): " + ", ".join(f"{z}={int((in_ring & (g.zone == z).values).sum())}" for z in sorted(g.zone.unique())))
S.append("  cells per ring: " + ", ".join(
    f"line {int(lines.id.iloc[i])}={int(L.points_in_rings(gx, gy, [lines.xy.iloc[i]]).sum())}" for i in ring_idx))
out_ext = (gx < ORD[0]) | (gx > ORD[2]) | (gy < ORD[1]) | (gy > ORD[3])
S.append(f"edge effect: {int(out_ext.sum())} cell centres lie outside the ordered extent (E {ORD[0]:.0f}-{ORD[2]:.0f}, "
         f"N {ORD[1]:.0f}-{ORD[3]:.0f}); grid outer edges are E {gb[0]:.0f}-{gb[2]:.0f}, N {gb[1]:.0f}-{gb[3]:.0f}. Labels and "
         f"rings beyond the ordered extent are not in the file, so distances near that edge can be too long. "
         f"Label anchors span N {names.n.min():.1f}-{names.n.max():.1f}.")
S.append(f"  cells outside the ordered extent, by zone: "
         + ", ".join(f"{z}={int((out_ext & (g.zone == z).values).sum())}" for z in sorted(g.zone.unique())))
S.append("")
S.append(f"not a layer - distance to nearest feat_code 0001 line ({len(fc1)} lines): min {d1.min():.2f}, median "
         f"{np.median(d1):.2f}, max {d1.max():.2f} m (checks/public_landline_dist_fc0001_unverified.csv)")
out_sum = os.path.join(L.CHECKS, "public_landline_summary.txt")
open(out_sum, "w", encoding="utf-8", newline="\n").write("\n".join(S) + "\n")
for s in S:
    log(s)


# ---------------------------------------------------------------- plots
def overlay(ax):
    for i in ring_idx:
        a = lines.xy.iloc[i]
        ax.plot(a[:, 0], a[:, 1], "-", color="red", lw=1.0)
    for _, r in tank.iterrows():
        ax.plot(r.easting, r.northing, "x", color="red", ms=6, mew=1.2)
        ax.annotate(f"{r.text} #{int(r.name_table_id)}", (r.easting, r.northing), fontsize=6, color="red",
                    xytext=(3, 3), textcoords="offset points")


p1 = L.quicklook(g, origin, part.ll2005_dist_tank_label_m.values,
                 "33  ll2005_dist_tank_label_m: distance to nearest Land-Line 2005 label 'Tank'/'Tanks'\n"
                 "(red x: label anchors; red rings: closed lines enclosing a 'Tank' label)",
                 "public_landline_dist_tank_label.png", overlay=overlay, cbar_label="m")
p2 = L.quicklook(g, origin, part.ll2005_in_tank_ring.values,
                 "33  ll2005_in_tank_ring: cell centre inside a closed line ring that encloses a 'Tank' label",
                 "public_landline_in_tank_ring.png", kind="class", classes=["no", "yes"], overlay=overlay)


def overlay_all(ax):
    cols = {fc: c for fc, c in zip(sorted(lines.feat_code.unique()),
                                   ["#e41a1c", "#ff7f00", "#984ea3", "#377eb8", "#999999", "#4daf4a", "#a65628",
                                    "#f781bf", "#000000", "#17becf", "#bcbd22", "#8c564b", "#1f77b4", "#ff00ff"])}
    seen = set()
    for a, fc in zip(lines.xy, lines.feat_code):
        ax.plot(a[:, 0], a[:, 1], "-", color=cols[fc], lw=0.7, label=None if fc in seen else f"line {fc}")
        seen.add(fc)
    ax.plot(points.e, points.n, ".", color="black", ms=2, label="points (all codes)")
    for _, r in names.iterrows():
        ax.annotate(r.text, (r.e, r.n), fontsize=5, color="black")
    ax.plot([ORD[0], ORD[2], ORD[2], ORD[0], ORD[0]], [ORD[1], ORD[1], ORD[3], ORD[3], ORD[1]], "--", color="black",
            lw=0.8, label="ordered extent")
    hd, lb = ax.get_legend_handles_labels()
    k = sorted(range(len(lb)), key=lambda i: lb[i])
    leg = ax.legend([hd[i] for i in k], [lb[i] for i in k], fontsize=6, loc="lower left", ncol=2)
    for h in leg.get_lines():
        h.set_linewidth(2.0)


p3 = L.quicklook(g, origin, np.where(part.ll2005_in_tank_ring == "yes", "yes", "no"),
                 "33  Land-Line 2005 inventory: all lines coloured by feat_code, all label texts at their anchor",
                 "public_landline_inventory.png", kind="class", classes=["no", "yes"], overlay=overlay_all)
for o in (out_tab, out_codes, out_lab, out_tank, out_part, out_unv, out_sum, p1, p2, p3):
    log.output(o)
