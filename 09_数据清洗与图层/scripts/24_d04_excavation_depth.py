"""24  Arup Drawing 4 "Foundation excavation depths for Barking Power Station" (PRA_002.pdf p2) -> cells.

The excavation areas are part of the raster map frame (pink tints over the aerial photograph); the legend patches
and the depth labels ("0.5m" ... "14.0m") are vector.  Nothing is typed in by hand:
  * legend key (depth -> RGB) is read from the vector legend patches;
  * tint measure m = (R+B)/2 - G.  The tints keep the m value of their legend colour on the raster
    (checked at every depth label: the raster under the label is sampled and compared with the legend);
  * pixel class thresholds are the midpoints between the m values of the legend colours; 3.0 and 14.0 (close in m)
    are separated by the red channel (midpoint of the two legend R values);
  * cell value: majority of the pixels of the cell (class 0 = no tint).

Columns written (checks/drawings_work/cells_d04.csv):
  d4_excav_depth_m       depth class (m) held by most pixels of the cell; 0 = not mapped as excavated
  d4_excav_frac          share of the cell's pixels with any excavation tint
  d4_excav_depth_max_m   deepest class that covers at least 10 % of the cell (keeps features narrower than a cell)
Checks: checks/drawings_d04_label_check.csv, checks/drawings_d04_class_counts.csv, checks/drawings_d04_overlay.png
Run: D:/anaconda3/python.exe -X utf8 -I scripts/24_d04_excavation_depth.py
"""
import os, json, importlib.util
import numpy as np
import pandas as pd
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("drawings_lib", os.path.join(HERE, "drawings_lib.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)

im, meta = L.load_mosaic("D04_Image_3")
d = L.load_vector("D04")
P = np.array(json.load(open(os.path.join(L.CHK, "drawings_registration_arup.json")))["frame_1to3000"]["matrix"])
g = L.grid()
log = []

# ---- legend from the vector layer
leg = [s for s in L.legend_swatches(d) if s["label"].replace(".", "").isdigit()]
leg = sorted(leg, key=lambda s: float(s["label"]))
depths = [float(s["label"]) for s in leg]
assert depths == [0.5, 1.0, 3.0, 5.0, 14.0], depths
mval = lambda rgb: (rgb[0] + rgb[2]) / 2 - rgb[1]
key = pd.DataFrame(dict(depth_m=depths, legend_R=[s["rgb"][0] for s in leg], legend_G=[s["rgb"][1] for s in leg],
                        legend_B=[s["rgb"][2] for s in leg], legend_m=[mval(s["rgb"]) for s in leg]))
title = [t["s"] for t in d["texts"] if "excavated" in t["s"] or "foundations (m)" in t["s"]]
log.append("legend heading (vector text): " + " ".join(title))
log.append(key.to_string(index=False))

# ---- pixel classes
a = im.astype(np.float32)
m = (a[..., 0] + a[..., 2]) / 2 - a[..., 1]
R = a[..., 0]
km = dict(zip(key.depth_m, key.legend_m)); kR = dict(zip(key.depth_m, key.legend_R))
t0 = km[0.5] / 2                              # no tint (m about 0 on the aerial) | 0.5
t1 = (km[0.5] + km[1.0]) / 2
t2 = (km[1.0] + km[3.0]) / 2
t3 = (max(km[3.0], km[14.0]) + km[5.0]) / 2   # {3.0, 14.0} | 5.0
tR = (kR[3.0] + kR[14.0]) / 2                 # 3.0 (light) | 14.0 (dark)
log.append("thresholds on m: none<%.2f<=0.5<%.2f<=1.0<%.2f<={3.0,14.0}<%.2f<=5.0 ; 14.0 if R<%.1f else 3.0" % (t0, t1, t2, t3, tR))
cls = np.zeros(m.shape, np.uint8)             # index into [0, 0.5, 1, 3, 5, 14]
cls[m >= t0] = 1
cls[m >= t1] = 2
cls[m >= t2] = np.where(R[m >= t2] < tR, 5, 3)
cls[m >= t3] = 4
VAL = np.array([0, 0.5, 1.0, 3.0, 5.0, 14.0])
# 5x5 majority filter (about 1 m) against JPEG noise on the faint 0.5 m tint
votes = np.stack([ndi.uniform_filter((cls == k).astype(np.float32), 5) for k in range(6)])
cls = votes.argmax(0).astype(np.uint8)

# ---- check at the depth labels (vector text): class under each label
rows = []
for t in d["texts"]:
    if t["s"].endswith("m") and t["font"] == "/ArialMT" and abs(t["m"][0] - 7.92) < 0.01 and t["x"] < 950 and t["s"][:-1].replace(".", "").isdigit():
        w = len(t["s"]) * 4.2
        c, r = L.RL.pt_to_px(meta, t["x"] + w / 2, t["y"] + 2.8)
        c, r = int(c[0]), int(r[0])
        win = cls[r - 12:r + 13, c - 12:c + 13]
        got = VAL[np.bincount(win.ravel(), minlength=6).argmax()]
        E, N = L.RL.apply_affine(P, [[t["x"] + w / 2, t["y"] + 2.8]])[0]
        rows.append(dict(label=t["s"], label_x_pt=t["x"], label_y_pt=t["y"], easting=round(E, 1), northing=round(N, 1),
                         m_median=float(np.median(m[r - 12:r + 13, c - 12:c + 13])), class_under_label_m=got,
                         agree=abs(got - float(t["s"][:-1])) < 1e-6))
LC = pd.DataFrame(rows)
LC.round(2).to_csv(os.path.join(L.CHK, "drawings_d04_label_check.csv"), index=False)
log.append("depth labels on the drawing: %d ; class under the label agrees with the label: %d" % (len(LC), int(LC.agree.sum())))

# ---- cells
E, N = L.pixel_bng(meta, P, cls.shape)
idx = L.pixel_cell_index(E, N, g)
cnt = L.cell_counts(idx, cls, 6, len(g))
tot = cnt.sum(1)
assert tot.min() > 0
maj = VAL[cnt.argmax(1)]
frac = 1 - cnt[:, 0] / tot
share = cnt / tot[:, None]
deep = np.zeros(len(g))
order = np.argsort(VAL)                        # ascending depth: 0, 0.5, 1, 3, 5, 14
for k in order[1:]:
    deep = np.where(share[:, k] >= 0.10, VAL[k], deep)
out = pd.DataFrame(dict(cell_id=g.cell_id, d4_excav_depth_m=maj, d4_excav_frac=np.round(frac, 3), d4_excav_depth_max_m=deep))
out.to_csv(os.path.join(L.WORK, "cells_d04.csv"), index=False)
cc = pd.DataFrame(dict(depth_m=np.sort(VAL)))
cc["cells_majority"] = [int((maj == v).sum()) for v in cc.depth_m]
cc["cells_max_depth_10pct"] = [int((deep == v).sum()) for v in cc.depth_m]
cc["pixels_in_grid"] = [int(cnt[:, list(VAL).index(v)].sum()) for v in cc.depth_m]
cc["area_ha_from_pixels"] = (cc.pixels_in_grid / tot.sum() * len(g) * 25 / 1e4).round(3)
cc.to_csv(os.path.join(L.CHK, "drawings_d04_class_counts.csv"), index=False)
log.append("pixels per cell: median %d" % np.median(tot))
log.append(cc.to_string(index=False))
ntint_out = int(((cls > 0) & (idx < 0)).sum())
log.append("tinted pixels outside the grid cells (whole map frame): %d (%.1f %% of all tinted pixels)" % (ntint_out, 100 * ntint_out / max((cls > 0).sum(), 1)))

to_px = lambda E_, N_: L.bng_to_px(meta, P, E_, N_)
L.overlay(im, to_px, g, pd.Series(maj).map(lambda v: "%g m" % v if v > 0 else "none"), os.path.join(L.CHK, "drawings_d04_overlay.png"),
          "Drawing 4: cell class outlines (majority)", holes=L.holes(), boundary=L.boundary_bng(), scale=0.6)
open(os.path.join(L.CHK, "drawings_d04_log.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
print("\n".join(log))
