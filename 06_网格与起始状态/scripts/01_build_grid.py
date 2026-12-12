"""5 m grid of the site with the Arup zone of every cell.

The zone of a cell is read from the tint of Arup Drawing 50 "Site zones" (Seg004 p8), using the
registration already fitted in 03_孔位定位核实 (checks/zones_fit_summary.json, RMSE 0.33 m).
No boundary is traced by hand.

Steps
  1. classify every pixel of the drawing by hue (same hue ranges as 05_分区统计与空间检验/scripts/01_zone_statistics.py);
  2. aggregate pixels to 5 m cells aligned to the British National Grid (cell edges at multiples of 5 m);
  3. a cell belongs to the site when at least half of its pixels carry a zone tint; holes left by labels
     and symbols are filled, the largest connected block is kept;
  4. cell zone = most frequent tint in the cell; cells without a clear tint take the zone of the nearest
     classified cell; for each zone only its largest connected block is kept, the rest is reassigned;
  5. cells inside the LIDAR pit (cooling water pump station shaft, a structure in 2019) are flagged.
Checks printed and written to checks/grid_summary.txt: site area against 17.9 ha (Arup), zone of each
Phase 1 hole from the grid against 05_分区统计与空间检验/checks/hole_zone.csv.

Inputs (read only): 03_孔位定位核实/work/mosaic/ZONES_Image_3.png + .json, 03_孔位定位核实/checks/zones_fit_summary.json,
                    05_分区统计与空间检验/checks/hole_zone.csv
Outputs: data/grid_cells.csv, checks/grid_summary.txt, checks/grid_zone_vs_hole_zone.csv
No random numbers. Run: D:/anaconda3/python.exe -X utf8 -I scripts/01_build_grid.py
"""
import os, sys, json, colorsys
import numpy as np
import pandas as pd
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
D_HOLES = os.path.join(BASE, "03_孔位定位核实")
D_ZONES = os.path.join(BASE, "05_分区统计与空间检验")
sys.path.insert(0, os.path.join(D_HOLES, "scripts"))
import rasterlib as RL  # noqa: E402

for d in ("data", "checks"):
    os.makedirs(os.path.join(ROOT, d), exist_ok=True)
LOG = open(os.path.join(ROOT, "checks", "grid_summary.txt"), "w", encoding="utf-8")


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.write(s + "\n")


CELL = 5.0
ZONES = ["North", "Central", "Texaco", "Breach"]
HUE = {"North": (60, 100), "Central": (25, 55), "Texaco": (180, 220), "Breach": (300, 340)}
PIT = (549114.5, 549140.5, 182238.5, 182257.5)     # 04_BGS钻孔核对/checks/lidar_summary.txt, pump station shaft

# ---------------------------------------------------------------- 1. pixel classification
im, meta = RL.load_mosaic("ZONES_Image_3")
P = np.array(json.load(open(os.path.join(D_HOLES, "checks", "zones_fit_summary.json")))["matrix"])
rgb = im.astype(float) / 255.0
mx, mn = rgb.max(2), rgb.min(2)
lum = (mx + mn) / 2
sat = np.where(mx > mn, (mx - mn) / np.where(lum > 0.5, 2 - mx - mn, mx + mn + 1e-9), 0)
d = mx - mn + 1e-9
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
ok = (mx * 255 > 150) & ((mx - mn) * 255 < 110) & (sat >= 0.25)      # same pixel filter as 03_孔位定位核实/scripts/12, plus a tint floor
cls = np.full(im.shape[:2], -1, np.int8)
for k, z in enumerate(ZONES):
    lo, hi = HUE[z]
    cls[ok & (hue >= lo) & (hue <= hi)] = k
say("== 1. pixels ==")
say("image", im.shape[1], "x", im.shape[0], "px; tinted pixels per zone:", {z: int((cls == k).sum()) for k, z in enumerate(ZONES)})

# ---------------------------------------------------------------- 2. pixels -> BNG -> 5 m cells
H, W = cls.shape
rows = np.arange(H) + 0.5
cols = np.arange(W) + 0.5
x_pt, _ = RL.px_to_pt(meta, cols, np.zeros(W))
_, y_pt = RL.px_to_pt(meta, np.zeros(H), rows)
E = x_pt[None, :] * P[0, 0] + y_pt[:, None] * P[1, 0] + P[2, 0]
N = x_pt[None, :] * P[0, 1] + y_pt[:, None] * P[1, 1] + P[2, 1]
e0 = np.floor(E.min() / CELL) * CELL
n0 = np.floor(N.min() / CELL) * CELL
ci = ((E - e0) // CELL).astype(int)
ri = ((N - n0) // CELL).astype(int)
nc, nr = ci.max() + 1, ri.max() + 1
tot = np.zeros((nr, nc)); np.add.at(tot, (ri, ci), 1)
cnt = np.zeros((len(ZONES), nr, nc))
for k in range(len(ZONES)):
    m = cls == k
    np.add.at(cnt[k], (ri[m], ci[m]), 1)
tint = cnt.sum(0)
say("\n== 2. grid ==")
say("origin (SW corner) E %.0f N %.0f; %d columns x %d rows of %.0f m; pixels per cell: median %d" % (e0, n0, nc, nr, CELL, np.median(tot[tot > 0])))

# ---------------------------------------------------------------- 3. site mask
frac = np.where(tot > 0, tint / np.maximum(tot, 1), 0)
mask = frac >= 0.5
mask = ndi.binary_closing(mask, structure=np.ones((3, 3)), iterations=1)
mask = ndi.binary_fill_holes(mask)
lab, n = ndi.label(mask)
if n > 1:
    sizes = ndi.sum(mask, lab, range(1, n + 1))
    say("connected blocks before keeping the largest:", n, "sizes:", sorted([int(s) for s in sizes], reverse=True)[:6])
    mask = lab == (1 + int(np.argmax(sizes)))

# ---------------------------------------------------------------- 4. zone of each cell
clear = mask & (tint >= 0.3 * tot) & (cnt.max(0) >= 0.6 * np.maximum(tint, 1))
zone = np.where(clear, cnt.argmax(0), -1)
_, idx = ndi.distance_transform_edt(zone < 0, return_indices=True)
zone = np.where(mask, zone[idx[0], idx[1]], -1)
for _ in range(2):                                   # keep one block per zone, reassign the rest
    keep = np.zeros_like(mask)
    for k in range(len(ZONES)):
        lab, n = ndi.label(zone == k)
        if n == 0: continue
        sizes = ndi.sum(zone == k, lab, range(1, n + 1))
        keep |= lab == (1 + int(np.argmax(sizes)))
    z2 = np.where(keep, zone, -1)
    _, idx = ndi.distance_transform_edt(z2 < 0, return_indices=True)
    zone = np.where(mask, z2[idx[0], idx[1]], -1)

rr, cc = np.nonzero(mask)
g = pd.DataFrame(dict(row=rr, col=cc, easting=e0 + (cc + 0.5) * CELL, northing=n0 + (rr + 0.5) * CELL,
                      zone=[ZONES[k] for k in zone[rr, cc]], tint_fraction=np.round(frac[rr, cc], 3)))
g["structure_2019"] = np.where((g.easting > PIT[0]) & (g.easting < PIT[1]) & (g.northing > PIT[2]) & (g.northing < PIT[3]), "pump_station_shaft", "")
g.insert(0, "cell_id", ["R%03dC%03d" % (a, b) for a, b in zip(g.row, g.col)])
g.to_csv(os.path.join(ROOT, "data", "grid_cells.csv"), index=False)

say("\n== 3. result ==")
say("cells in site:", len(g), "; area %.2f ha (Arup: 17.9 ha)" % (len(g) * CELL * CELL / 1e4))
za = g.groupby("zone").size()
say("cells per zone:", za.to_dict(), "; ha:", (za * CELL * CELL / 1e4).round(2).to_dict())
say("cells flagged as pump station shaft:", int((g.structure_2019 != "").sum()))
say("cells whose zone was filled from a neighbour (no clear tint):", int((mask & ~clear).sum()))

# ---------------------------------------------------------------- 5. check against the hole zones
hz = pd.read_csv(os.path.join(D_ZONES, "checks", "hole_zone.csv"))
hz["col"] = ((hz.easting - e0) // CELL).astype(int)
hz["row"] = ((hz.northing - n0) // CELL).astype(int)
inside = (hz.row >= 0) & (hz.row < nr) & (hz.col >= 0) & (hz.col < nc)
hz["grid_zone"] = [ZONES[zone[a, b]] if (i and zone[a, b] >= 0) else "outside_grid" for a, b, i in zip(hz.row.clip(0, nr - 1), hz.col.clip(0, nc - 1), inside)]
hz["agree"] = hz.grid_zone == hz.zone
hz[["hole_id", "easting", "northing", "zone", "grid_zone", "agree"]].to_csv(os.path.join(ROOT, "checks", "grid_zone_vs_hole_zone.csv"), index=False)
say("\n== 4. Phase 1 holes: zone from the grid against zone from the tint at the symbol ==")
say("holes:", len(hz), "; agree:", int(hz.agree.sum()), "; outside grid:", int((hz.grid_zone == "outside_grid").sum()))
say(hz[~hz.agree][["hole_id", "zone", "grid_zone"]].to_string(index=False) if (~hz.agree).any() else "all agree")
LOG.close()
