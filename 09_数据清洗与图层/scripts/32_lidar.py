"""32  EA 1 m LIDAR composite DTM -> per-cell mean elevation and within-cell range.

Input : 01_资料/公开数据/ea_lidar_composite_dtm_1m_site_bbox_wcs.tif
        Georeferencing is read from the GeoTIFF tags with tifffile: ModelTransformationTag (34264) gives origin and
        pixel size, GeoKeyDirectoryTag (34735) gives the projected CRS code, GDAL_NODATA (42113) the nodata value.
Layers: lidar_dtm_mean_mOD   continuous  mean of the 25 one-metre pixels inside the 5 m cell
        lidar_dtm_range_m    continuous  max - min of the same 25 pixels
        A cell gets a value only if all 25 pixels exist and are valid; otherwise both columns are blank.
        Grid cell edges fall on whole metres and so do the pixel edges, so each cell takes exactly 25 whole pixels
        (no resampling). The script asserts this.
Checks: (1) pixels below -2 mOD must reproduce the pump-shaft pit found in folder 04 (420 px, E 549114-549141,
            N 182238-182258 as pixel edges, min -9.705 mOD);
        (2) the two Land-Line 2005 text labels 'Dagenham Breach' are looked up in the DTM (coarse);
        (3) independent of folder 04: the edge of the largest connected area below 0 mOD is compared with the
            Land-Line 2005 lines, with a scan of whole-metre shifts within +/-10 m.
Output: checks/public_part_lidar.csv, checks/public_lidar_alignment.txt, checks/public_lidar_summary.txt,
        checks/public_lidar_pit_cells.csv, checks/public_lidar_mean.png, checks/public_lidar_range.png,
        checks/public_lidar_log.txt

Run: D:/anaconda3/python.exe -X utf8 -I scripts/32_lidar.py
"""
import importlib.util
import os
import sqlite3
import warnings

import numpy as np
import pandas as pd
import tifffile
from scipy import ndimage

_s = importlib.util.spec_from_file_location("public_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "public_lib.py"))
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)

log = L.Log("public_lidar_log.txt")
for p in (L.LIDAR, L.GRID_CSV, L.HOLES_CSV, L.GPKG):
    log.input(p)

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    with tifffile.TiffFile(L.LIDAR) as t:
        page = t.pages[0]
        a = page.asarray().astype("float64")
        mt = [float(v) for v in page.tags[34264].value]
        gk = [int(v) for v in page.tags[34735].value]
        nodata_txt = str(page.tags[42113].value).strip().strip("\x00")
        dtype = str(page.dtype)
keys = {gk[i]: gk[i + 3] for i in range(4, len(gk), 4)}
x0, y0, dx, dy = mt[3], mt[7], mt[0], mt[5]
h, w = a.shape
A = []
A.append(f"file: {L.rel(L.LIDAR)}")
A.append(f"raster: {w} x {h} px, dtype {dtype}")
A.append(f"ModelTransformationTag (34264): {mt}")
A.append(f"GeoKeyDirectoryTag (34735): {gk}")
A.append(f"  GTModelTypeGeoKey(1024)={keys.get(1024)} (1 = projected), GTRasterTypeGeoKey(1025)={keys.get(1025)} "
         f"(1 = PixelIsArea), ProjectedCSTypeGeoKey(3072)={keys.get(3072)}")
A.append(f"GDAL_NODATA (42113): {nodata_txt}")
assert mt[1] == 0 and mt[2] == 0 and mt[4] == 0 and mt[6] == 0, "rotated raster not handled"
assert dx == 1.0 and dy == -1.0, "pixel size is not 1 m"
assert keys.get(3072) == 27700, "raster is not EPSG:27700"
assert keys.get(1025) == 1, "raster is not PixelIsArea"
assert float(x0).is_integer() and float(y0).is_integer()
A.append(f"=> upper-left corner E {x0:.1f}, N {y0:.1f}; pixel 1 m; extent E {x0:.0f}-{x0 + w:.0f}, N {y0 - h:.0f}-{y0:.0f}")
nodata = float(nodata_txt)
valid = a > nodata / 2
A.append(f"valid pixels: {int(valid.sum())} of {a.size}; min {a[valid].min():.3f}, max {a[valid].max():.3f} mOD")

# ---- check 1: pump-shaft pit (folder 04)
pit = valid & (a < -2.0)
rr, cc = np.where(pit)
pit_e = (x0 + cc.min(), x0 + cc.max() + 1)          # pixel edges
pit_n = (y0 - rr.max() - 1, y0 - rr.min())
A.append("")
A.append("check 1 - pixels below -2 mOD (pump-shaft pit located in 04_BGS钻孔核对):")
A.append(f"  n = {int(pit.sum())}; pixel edges E {pit_e[0]:.0f}-{pit_e[1]:.0f}, N {pit_n[0]:.0f}-{pit_n[1]:.0f}; "
         f"pixel centres E {pit_e[0] + .5:.1f}-{pit_e[1] - .5:.1f}, N {pit_n[0] + .5:.1f}-{pit_n[1] - .5:.1f}; "
         f"min {a[pit].min():.3f} mOD")
exp = (int(pit.sum()) == 420 and pit_e == (549114.0, 549141.0) and pit_n == (182238.0, 182258.0)
       and abs(a[pit].min() + 9.705) < 0.001)
A.append("  expected: 420 px, E 549114-549141, N 182238-182258, min -9.705 mOD  ->  " + ("MATCH" if exp else "MISMATCH"))
A.append("  (this confirms the file is read the same way as in folder 04; it is not an independent position check)")

# ---- check 2: Land-Line 'Dagenham Breach' labels
con = sqlite3.connect("file:" + L.GPKG.replace("\\", "/") + "?mode=ro", uri=True)
A.append("")
A.append("check 2 - Land-Line 2005 text labels 'Dagenham Breach' looked up in the DTM (label anchor point):")
for nid, txt, blob in con.execute("select id, text, geom from landline_name_2005 where text = 'Dagenham Breach' order by id"):
    _, _, xy = L.gpkg_geom(blob)
    e, n = xy[0]
    c, r = int(np.floor(e - x0)), int(np.floor(y0 - n))
    win = a[max(r - 10, 0):r + 11, max(c - 10, 0):c + 11]
    A.append(f"  name id {nid} at E {e:.2f}, N {n:.2f}: DTM {a[r, c]:.3f} mOD; 21 x 21 px window min {win.min():.3f}, "
             f"max {win.max():.3f}, share of pixels <= 0 mOD {np.mean(win <= 0):.2f}")
A.append("  (only a coarse check: one label lies on a flat surface just below 0 mOD, the other on ground above 0 mOD;")
A.append("   the file does not say what each label names)")

# ---- check 3: edge of the largest connected area below 0 mOD against Land-Line 2005 line work
lab, ncomp = ndimage.label(valid & (a < 0.0))
sizes = ndimage.sum(valid & (a < 0.0), lab, range(1, ncomp + 1))
comp = lab == (int(np.argmax(sizes)) + 1)
edge = comp & ~ndimage.binary_erosion(comp)
edge[0, :] = edge[-1, :] = False
edge[:, 0] = edge[:, -1] = False                      # drop pixels cut by the raster border
er, ec = np.where(edge)
ex, ey = x0 + ec + 0.5, y0 - er - 0.5
by_code = {}
for fc, blob in con.execute("select feat_code, geom from landline_line_2005 order by id"):
    by_code.setdefault(fc, []).append(L.gpkg_geom(blob)[2])
con.close()
med = {fc: float(np.median(L.dist_to_segments(ex, ey, ls))) for fc, ls in by_code.items()}
best_fc = min(med, key=med.get)
A.append("")
A.append("check 3 - independent of folder 04: edge of the largest connected area below 0 mOD in the DTM against the")
A.append("          Land-Line 2005 lines (vector data, surveyed separately from the LIDAR)")
A.append(f"  largest area below 0 mOD: {int(comp.sum())} px; edge pixels not on the raster border: {len(ex)} "
         f"(E {ex.min():.1f}-{ex.max():.1f}, N {ey.min():.1f}-{ey.max():.1f})")
A.append("  median distance from the edge pixels to the nearest line, per feat_code: "
         + ", ".join(f"{fc}={med[fc]:.1f}" for fc in sorted(med, key=med.get)) + " m")
A.append(f"  the code with the lowest median is {best_fc} (picked by this number only; the file does not describe the code)")
d0 = L.dist_to_segments(ex, ey, by_code[best_fc])
A.append(f"  feat_code {best_fc}, no shift: median {np.median(d0):.2f} m, p75 {np.percentile(d0, 75):.2f} m, "
         f"share within 2 m {np.mean(d0 <= 2):.2f}")
scan = {}
for sx in range(-10, 11):
    for sy in range(-10, 11):
        scan[(sx, sy)] = float(np.median(L.dist_to_segments(ex + sx, ey + sy, by_code[best_fc])))
bs = min(scan, key=scan.get)
A.append(f"  shifting the DTM edge by whole metres within +/-10 m (441 shifts): lowest median {scan[bs]:.2f} m at "
         f"dE {bs[0]:+d}, dN {bs[1]:+d}; median at shifts of 5 m: "
         + ", ".join(f"({sx:+d},{sy:+d}) {scan[(sx, sy)]:.2f}" for sx, sy in ((5, 0), (-5, 0), (0, 5), (0, -5)))
         + "; at 10 m: " + ", ".join(f"({sx:+d},{sy:+d}) {scan[(sx, sy)]:.2f}" for sx, sy in ((10, 0), (-10, 0), (0, 10), (0, -10))))
A.append("  reading: the DTM and the 2005 vector line work agree to about 2 m at this edge; the two were surveyed at")
A.append("  different dates, so part of the residual can be real change. No shift is applied to the DTM.")

# ---- per-cell statistics
g, origin = L.load_grid()
assert float(origin[0]).is_integer() and float(origin[1]).is_integer(), "grid edges are not on whole metres"
mean = np.full(len(g), np.nan)
rng = np.full(len(g), np.nan)
npx = np.zeros(len(g), int)
for i, (e, n) in enumerate(zip(g.easting.values, g.northing.values)):
    c0 = int(round(e - L.CELL / 2 - x0))
    r0 = int(round(y0 - (n + L.CELL / 2)))
    if c0 < 0 or r0 < 0 or c0 + 5 > w or r0 + 5 > h:
        continue
    blk = a[r0:r0 + 5, c0:c0 + 5]
    v = valid[r0:r0 + 5, c0:c0 + 5]
    npx[i] = int(v.sum())
    if npx[i] == 25:
        mean[i] = blk.mean()
        rng[i] = blk.max() - blk.min()
part = pd.DataFrame({"cell_id": g.cell_id, "lidar_dtm_mean_mOD": np.round(mean, 3), "lidar_dtm_range_m": np.round(rng, 3),
                     "lidar_n_valid_px": npx})
out_part = os.path.join(L.CHECKS, "public_part_lidar.csv")
part.to_csv(out_part, index=False, encoding="utf-8")

# cells touching the pit
pit_cells = []
for i, (e, n) in enumerate(zip(g.easting.values, g.northing.values)):
    c0 = int(round(e - L.CELL / 2 - x0))
    r0 = int(round(y0 - (n + L.CELL / 2)))
    if 0 <= c0 <= w - 5 and 0 <= r0 <= h - 5:
        k = int(pit[r0:r0 + 5, c0:c0 + 5].sum())
        if k:
            pit_cells.append({"cell_id": g.cell_id[i], "easting": e, "northing": n, "zone": g.zone[i],
                              "structure_2019": g.structure_2019[i], "n_px_below_minus2": k,
                              "lidar_dtm_mean_mOD": round(mean[i], 3), "lidar_dtm_range_m": round(rng[i], 3)})
pc = pd.DataFrame(pit_cells)
out_pit = os.path.join(L.CHECKS, "public_lidar_pit_cells.csv")
pc.to_csv(out_pit, index=False, encoding="utf-8-sig")
A.append("")
A.append(f"grid cells containing at least one pit pixel (< -2 mOD): {len(pc)} "
         f"(listed in checks/public_lidar_pit_cells.csv; values of structure_2019 there: "
         f"{sorted(set(str(v) for v in pc.structure_2019)) if len(pc) else '-'})")
out_al = os.path.join(L.CHECKS, "public_lidar_alignment.txt")
open(out_al, "w", encoding="utf-8", newline="\n").write("\n".join(A) + "\n")
for s in A:
    log(s)

S = [f"source: {L.rel(L.LIDAR)}",
     f"cells: {len(part)}; with value: {int(part.lidar_dtm_mean_mOD.notna().sum())}; blank: {int(part.lidar_dtm_mean_mOD.isna().sum())} "
     f"(cell not fully inside the raster or contains nodata)"]
for col, unit in (("lidar_dtm_mean_mOD", "mOD"), ("lidar_dtm_range_m", "m")):
    v = part[col].dropna()
    q = v.quantile([0.05, 0.25, 0.5, 0.75, 0.95])
    S.append(f"{col}: min {v.min():.3f}, p5 {q[0.05]:.3f}, p25 {q[0.25]:.3f}, median {q[0.5]:.3f}, p75 {q[0.75]:.3f}, "
             f"p95 {q[0.95]:.3f}, max {v.max():.3f} {unit}")
    S.append("  by zone (median; min-max): " + "; ".join(
        f"{z} {part[col][g.zone == z].median():.2f} ({part[col][g.zone == z].min():.2f} to {part[col][g.zone == z].max():.2f})"
        for z in sorted(g.zone.unique())))
S.append(f"cells with mean below 0 mOD: {int((part.lidar_dtm_mean_mOD < 0).sum())}; below -2 mOD: {int((part.lidar_dtm_mean_mOD < -2).sum())}")
S.append(f"cells with range above 1 m: {int((part.lidar_dtm_range_m > 1).sum())}; above 3 m: {int((part.lidar_dtm_range_m > 3).sum())}")
if len(pc):
    nopit = ~g.cell_id.isin(pc.cell_id)
    v = part.lidar_dtm_mean_mOD[nopit].dropna()
    S.append(f"excluding the {len(pc)} pit cells: lidar_dtm_mean_mOD min {v.min():.3f}, median {v.median():.3f}, max {v.max():.3f} mOD")
out_sum = os.path.join(L.CHECKS, "public_lidar_summary.txt")
open(out_sum, "w", encoding="utf-8", newline="\n").write("\n".join(S) + "\n")
for s in S:
    log(s)


def overlay(ax):
    ax.plot([pit_e[0], pit_e[1], pit_e[1], pit_e[0], pit_e[0]], [pit_n[0], pit_n[0], pit_n[1], pit_n[1], pit_n[0]],
            "-", color="red", lw=1.0)


p1 = L.quicklook(g, origin, part.lidar_dtm_mean_mOD.values,
                 "32  lidar_dtm_mean_mOD: mean of 25 px of the EA 1 m composite DTM per 5 m cell (red box: pit < -2 mOD)",
                 "public_lidar_mean.png", overlay=overlay, cbar_label="mOD")
p2 = L.quicklook(g, origin, part.lidar_dtm_range_m.values,
                 "32  lidar_dtm_range_m: max - min of the 25 px per 5 m cell (red box: pit < -2 mOD)",
                 "public_lidar_range.png", overlay=overlay, cbar_label="m")
for o in (out_part, out_al, out_sum, out_pit, p1, p2):
    log.output(o)
