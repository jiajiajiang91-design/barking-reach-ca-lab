"""31  EA Historic Landfill Sites -> per-cell yes/no layers.

Input : 01_资料/公开数据/ea_historic_landfill_bbox1km.geojson  (6 polygons; the file declares crs EPSG:27700)
Layers: ea_hld_dagenham_dock  yes/no  cell centre inside polygon hld_ref = EAHLD11427 (site_name "Dagenham Dock")
        ea_hld_any            yes/no  cell centre inside any polygon of the file
        ea_hld_ref            hld_ref of the polygon(s) containing the cell centre ('' if none; ';'-joined if several)
        ea_hld_dagenham_dock_dist_m  continuous  distance from the cell centre to polygon EAHLD11427 (0 if inside).
                              Added because the yes/no layer turned out almost constant (see summary).
Rule  : even-odd point-in-polygon on the cell centre (easting, northing of grid_cells.csv). No coordinate
        conversion: the script stops if the declared CRS is not EPSG:27700.
Output: checks/public_part_landfill.csv, checks/public_landfill_polygons.csv, checks/public_landfill_summary.txt,
        checks/public_landfill_dagenham_dock.png, checks/public_landfill_any.png,
        checks/public_landfill_dagenham_dock_dist.png, checks/public_landfill_log.txt

Run: D:/anaconda3/python.exe -X utf8 -I scripts/31_landfill.py
"""
import importlib.util
import json
import os

import numpy as np
import pandas as pd

_s = importlib.util.spec_from_file_location("public_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "public_lib.py"))
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)

TARGET = "EAHLD11427"
log = L.Log("public_landfill_log.txt")
log.input(L.LANDFILL)
log.input(L.GRID_CSV)
log.input(L.HOLES_CSV)

d = json.load(open(L.LANDFILL, encoding="utf-8"))
crs = d.get("crs", {}).get("properties", {}).get("name")
log("declared crs:", crs, "| top-level keys:", sorted(d.keys()), "| features:", len(d["features"]))
assert crs == "EPSG:27700", "file is not declared as EPSG:27700; no conversion is implemented here"

g, origin = L.load_grid()
gb = L.grid_bbox(g)
log("grid:", len(g), "cells | outer edges E %.1f-%.1f, N %.1f-%.1f" % (gb[0], gb[2], gb[1], gb[3]))
x, y = g.easting.values, g.northing.values


def polys(geom):
    """List of polygons, each a list of rings (outer first)."""
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return geom["coordinates"]
    raise ValueError(geom["type"])


rows, inside, edge_d, outlines = [], {}, {}, {}
for f in d["features"]:
    p = f["properties"]
    pl = polys(f["geometry"])
    rings = [np.asarray(r, float) for poly in pl for r in poly]
    allxy = np.vstack(rings)
    area = sum(L.ring_area(poly[0]) - sum(L.ring_area(h) for h in poly[1:]) for poly in pl)
    m = L.points_in_rings(x, y, rings)
    ref = p["hld_ref"]
    inside[ref] = m
    edge_d[ref] = L.dist_to_segments(x, y, rings)
    outlines[ref] = rings
    row = {"feature_id": f.get("id"), "geometry_type": f["geometry"]["type"], "n_polygons": len(pl),
           "n_rings": len(rings), "n_vertices": int(sum(len(r) for r in rings)),
           "bbox_e_min": round(allxy[:, 0].min(), 2), "bbox_n_min": round(allxy[:, 1].min(), 2),
           "bbox_e_max": round(allxy[:, 0].max(), 2), "bbox_n_max": round(allxy[:, 1].max(), 2),
           "area_m2_from_coordinates": round(area, 1),
           "overlaps_grid_bbox": "yes" if (allxy[:, 0].min() < gb[2] and allxy[:, 0].max() > gb[0]
                                           and allxy[:, 1].min() < gb[3] and allxy[:, 1].max() > gb[1]) else "no",
           "grid_cells_centre_inside": int(m.sum()),
           "min_dist_cell_centre_to_boundary_m": round(float(edge_d[ref].min()), 2)}
    row.update({"prop_" + k: ("" if v is None else v) for k, v in p.items()})   # every property, verbatim
    rows.append(row)
inv = pd.DataFrame(rows).sort_values("prop_hld_ref")
out_inv = os.path.join(L.CHECKS, "public_landfill_polygons.csv")
inv.to_csv(out_inv, index=False, encoding="utf-8-sig")

# data-licence text: look for any key that could carry it (top level or properties)
lic_keys = [k for k in d.keys() if k not in ("type", "crs", "features")]
prop_keys = sorted({k for f in d["features"] for k in f["properties"]})
cand = [k for k in prop_keys if any(s in k.lower() for s in ("copyright", "attribution", "terms", "licence_text", "license"))]
log("property keys:", ", ".join(prop_keys))
log("top-level keys other than type/crs/features:", lic_keys if lic_keys else "none")
log("property keys that could carry a data-licence statement:", cand if cand else "none",
    "(lic_hold, lic_issue, lic_surren, licenced, licholdadd, nolicreq describe the waste licence, not the data licence)")

assert TARGET in inside, TARGET + " not in file"
tp = inv[inv.prop_hld_ref == TARGET].iloc[0]
log("target polygon:", TARGET, "| site_name:", repr(tp.prop_site_name), "| site_add:", repr(tp.prop_site_add))
log("area check (declared-CRS sanity): from coordinates", tp.area_m2_from_coordinates, "m2 | attribute Shape__Area",
    tp.prop_Shape__Area)

any_m = np.zeros(len(g), bool)
refs = np.array([""] * len(g), dtype=object)
for ref in sorted(inside):
    any_m |= inside[ref]
    refs[inside[ref]] = [r + (";" if r else "") + ref for r in refs[inside[ref]]]
part = pd.DataFrame({"cell_id": g.cell_id,
                     "ea_hld_dagenham_dock": np.where(inside[TARGET], "yes", "no"),
                     "ea_hld_any": np.where(any_m, "yes", "no"),
                     "ea_hld_ref": refs,
                     "ea_hld_dagenham_dock_dist_m": np.round(np.where(inside[TARGET], 0.0, edge_d[TARGET]), 2)})
out_part = os.path.join(L.CHECKS, "public_part_landfill.csv")
part.to_csv(out_part, index=False, encoding="utf-8")

S = []
S.append(f"source: {L.rel(L.LANDFILL)} (declared crs {crs}; coordinates used as stored)")
S.append(f"polygons in file: {len(inv)}; polygons whose bbox overlaps the grid bbox: "
         + ", ".join(inv[inv.overlaps_grid_bbox == 'yes'].prop_hld_ref) )
S.append("")
for col in ("ea_hld_dagenham_dock", "ea_hld_any"):
    S.append(f"{col}: " + ", ".join(f"{k}={v}" for k, v in part[col].value_counts().sort_index().items())
             + f" (of {len(part)} cells)")
    S.append("  by zone (yes): " + ", ".join(f"{z}={int(((part[col] == 'yes') & (g.zone == z)).sum())}/{int((g.zone == z).sum())}"
                                             for z in sorted(g.zone.unique())))
S.append("ea_hld_ref: " + ", ".join(f"{k or '(none)'}={v}" for k, v in part.ea_hld_ref.value_counts().items()))
S.append("cells where ea_hld_any differs from ea_hld_dagenham_dock: " + str(int((part.ea_hld_any != part.ea_hld_dagenham_dock).sum())))
S.append("")
S.append(f"sensitivity to boundary position ({TARGET}): cell centres within d of the polygon boundary")
for dd in (1.0, 2.5, 5.0, 10.0):
    S.append(f"  d <= {dd:>4} m: {int((edge_d[TARGET] <= dd).sum())} cells")
yes = inside[TARGET]
S.append(f"extent of yes cells (centres): E {x[yes].min():.1f}-{x[yes].max():.1f}, N {y[yes].min():.1f}-{y[yes].max():.1f}"
         if yes.any() else "no yes cells")
if yes.any():
    S.append(f"distance of the yes cell centres from the polygon boundary: min {edge_d[TARGET][yes].min():.2f} m, "
             f"max {edge_d[TARGET][yes].max():.2f} m (all yes cells lie on the grid's eastern edge)")
dd = part.ea_hld_dagenham_dock_dist_m
S.append(f"ea_hld_dagenham_dock_dist_m: min {dd.min():.2f}, median {dd.median():.2f}, max {dd.max():.2f} m; "
         f"n={dd.notna().sum()}, blank={dd.isna().sum()}")
S.append("  by zone (median): " + ", ".join(f"{z}={dd[g.zone == z].median():.1f}" for z in sorted(g.zone.unique())))
h = L.load_holes()
hin = L.points_in_rings(h.easting.values, h.northing.values, outlines[TARGET])
S.append(f"holes of holes_master.csv inside {TARGET}: {int(hin.sum())} of {len(h)} (plot overlay only; no contamination data used)")
out_sum = os.path.join(L.CHECKS, "public_landfill_summary.txt")
open(out_sum, "w", encoding="utf-8", newline="\n").write("\n".join(S) + "\n")
for s in S:
    log(s)


def overlay(ax):
    for ref, rings in outlines.items():
        for r in rings:
            ax.plot(r[:, 0], r[:, 1], "-", color="red" if ref == TARGET else "blue", lw=1.0)


p1 = L.quicklook(g, origin, part.ea_hld_dagenham_dock.values,
                 "31  ea_hld_dagenham_dock: cell centre inside EA historic landfill EAHLD11427 'Dagenham Dock' (red outline)",
                 "public_landfill_dagenham_dock.png", kind="class", classes=["no", "yes"], overlay=overlay)
p2 = L.quicklook(g, origin, part.ea_hld_any.values,
                 "31  ea_hld_any: cell centre inside any EA historic landfill polygon (red: EAHLD11427, blue: others)",
                 "public_landfill_any.png", kind="class", classes=["no", "yes"], overlay=overlay)
p3 = L.quicklook(g, origin, part.ea_hld_dagenham_dock_dist_m.values,
                 "31  ea_hld_dagenham_dock_dist_m: distance from cell centre to EAHLD11427 'Dagenham Dock' (0 inside)",
                 "public_landfill_dagenham_dock_dist.png", overlay=overlay, cbar_label="m")
for o in (out_part, out_inv, out_sum, p1, p2, p3):
    log.output(o)
