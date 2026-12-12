"""Locate EA 1 m LIDAR DTM cells below -2 mOD, separate connected components of
below-0 mOD cells, and compute percentile statistics for the rest of the DTM.

Interpretation
  - The 420 cells below -2 mOD (E 549114.5-549140.5, N 182238.5-182257.5,
    min -9.705 mOD) form an isolated 27 m x 20 m pit inside dry land (+1.5 to
    +2.2 mOD). On Arup Drawing 4 (Seg001 p.94) it coincides with the circular
    cooling water pump house / intake shaft of the power station.
  - The Dagenham Breach surface water is a separate component ~260 m to the NE
    (20,680 cells, E 549204.5-549349.5, N 182519.5-182725.5, -0.362 to 0.000 mOD).
  - Percentile statistics are given for all valid cells and for cells >= -2 mOD.

Input : 01_资料/公开数据/ea_lidar_composite_dtm_1m_site_bbox_wcs.tif
        (EPSG:27700, 1 m, ModelTransformationTag gives the origin)
Output: checks/lidar_negative_cells.csv
        checks/lidar_summary.txt

Run: D:/anaconda3/python.exe scripts/06_lidar_negative.py
"""
import csv
import os
from collections import deque

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
TIF = os.path.join(BASE, "01_资料/公开数据", "ea_lidar_composite_dtm_1m_site_bbox_wcs.tif")
OUT = os.path.join(ROOT, "checks")

with tifffile.TiffFile(TIF) as t:
    page = t.pages[0]
    a = page.asarray().astype("float64")
    mt = page.tags[34264].value  # ModelTransformationTag
    x0, y0 = mt[3], mt[7]
    dx, dy = mt[0], mt[5]

nodata = -3.4028234663852886e38
valid = a > nodata / 2
vals = a[valid]
vals_ge_m2 = vals[vals >= -2.0]
h, w = a.shape

print("shape", a.shape, "valid", int(valid.sum()), "min", round(float(vals.min()), 3), "max", round(float(vals.max()), 3))
print("origin", x0, y0, "pixel", dx, dy)

rows = []
for thr in (-2.0, 0.0, 1.0):
    m = valid & (a < thr)
    print(f"below {thr}: {int(m.sum())}")
    if thr == -2.0:
        for r, c in zip(*np.where(m)):
            rows.append({
                "row": int(r), "col": int(c),
                "easting": round(x0 + dx * (c + 0.5), 3),
                "northing": round(y0 + dy * (r + 0.5), 3),
                "elevation_mOD": round(float(a[r, c]), 3),
            })

# Connected components of < 0 mOD cells to separate Dagenham Breach water from the on-site pit
m0 = valid & (a < 0.0)
vis = np.zeros_like(m0)
comps = []
for rr in range(h):
    for cc in range(w):
        if m0[rr, cc] and not vis[rr, cc]:
            q = deque([(rr, cc)])
            vis[rr, cc] = True
            pts = []
            while q:
                y, x = q.popleft()
                pts.append((y, x))
                for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= ny < h and 0 <= nx < w and m0[ny, nx] and not vis[ny, nx]:
                        vis[ny, nx] = True
                        q.append((ny, nx))
            ys = [p[0] for p in pts]
            xs = [p[1] for p in pts]
            zs = [a[p[0], p[1]] for p in pts]
            comps.append({
                "n_cells": len(pts),
                "e_min": round(x0 + dx * (min(xs) + 0.5), 1),
                "e_max": round(x0 + dx * (max(xs) + 0.5), 1),
                "n_min": round(y0 + dy * (max(ys) + 0.5), 1),
                "n_max": round(y0 + dy * (min(ys) + 0.5), 1),
                "z_min": round(float(min(zs)), 3),
                "z_max": round(float(max(zs)), 3),
            })
comps.sort(key=lambda d: d["n_cells"], reverse=True)

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "lidar_negative_cells.csv"), "w", newline="", encoding="utf-8") as f:
    wcsv = csv.DictWriter(f, fieldnames=["row", "col", "easting", "northing", "elevation_mOD"])
    wcsv.writeheader()
    wcsv.writerows(rows)

pcts = [0, 1, 5, 10, 25, 50, 75, 90, 95, 99, 100]
p_all_str = ", ".join(f"p{p}={np.percentile(vals, p):.3f}" for p in pcts)
p_rest_str = ", ".join(f"p{p}={np.percentile(vals_ge_m2, p):.3f}" for p in pcts)

e = [r["easting"] for r in rows]
n = [r["northing"] for r in rows]
z = [r["elevation_mOD"] for r in rows]

summary = [
    f"source: {os.path.basename(TIF)}",
    f"raster: {w} x {h} px, 1 m, EPSG:27700 (origin E {x0:.1f}, N {y0:.1f})",
    f"valid cells: {int(valid.sum())}; nodata cells: {int((~valid).sum())}",
    f"elevation range (all valid): {vals.min():.3f} to {vals.max():.3f} mOD",
    f"percentiles (all valid, mOD): {p_all_str}",
    f"percentiles (cells >= -2 mOD, n={len(vals_ge_m2)}, mOD): {p_rest_str}",
    "",
    f"cells below -2 mOD: {len(rows)}",
    f"  bounding box: E {min(e):.1f}-{max(e):.1f}, N {min(n):.1f}-{max(n):.1f}",
    f"  elevation range: {min(z):.3f} to {max(z):.3f} mOD",
    f"  centroid: E {sum(e)/len(e):.1f}, N {sum(n)/len(n):.1f}",
    "",
    f"cells below 0 mOD: {int(m0.sum())} (top connected components):",
]
for i, c in enumerate(comps[:4], 1):
    summary.append(
        f"  C{i}: n={c['n_cells']}, E {c['e_min']}-{c['e_max']}, N {c['n_min']}-{c['n_max']}, "
        f"z {c['z_min']} to {c['z_max']} mOD"
    )
summary.extend([
    "",
    "Interpretation (corrected 2026-12-03):",
    "  - Component C1 (20,680 cells, NE E 549204.5-549349.5, N 182519.5-182725.5, z -0.362 to 0.000 mOD)",
    "    is the flat water surface of Dagenham Breach east/northeast of the site.",
    "  - Component C2 (529 cells < 0 mOD, containing all 420 cells < -2 mOD, E 549112.5-549141.5,",
    "    N 182237.5-182259.5, z down to -9.705 mOD) is completely isolated inside dry land (+1.5 to +2.2 mOD)",
    "    ~260 m southwest of Dagenham Breach. Overlaid on Arup Drawing 4 (Seg001 p.94), it matches the",
    "    circular concrete Cooling Water Pump House / intake caisson of the demolished power station.",
    "  - It is NOT the Dagenham Breach water body (correcting the earlier erroneous note). For grid",
    "    modelling, treat it as a demolished subterranean structure/void (or exclude from natural ground",
    "    elevation statistics); do not treat it as natural water or Made Ground thickness.",
])
with open(os.path.join(OUT, "lidar_summary.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(summary) + "\n")
print("\n".join(summary))
