"""26  Arup Drawing 5 "Potential sources related to current land uses" (PRA_002.pdf p3, 1:3,000) -> cells.

On-site features are opaque colour fills in the raster map frame (JPEG, over an aerial photograph); the legend is
vector.  A pixel takes legend class k when its colour is within TOL (largest channel difference) of the legend patch
colour and k is the nearest legend colour; a 3x3 opening removes single-pixel matches on the aerial.  Legend colours
closer to each other than 2*TOL cannot be told apart and are merged (labels joined with " | ").
Legend items drawn as hatch or lines ("Cooling water underground pipes", "Cooling water tunnel", "Fuel distillate
pipeline") are not extracted here.

Cell rule: d5_structure = most frequent class if matched pixels are at least half of the cell, else "none";
d5_structure_frac = share of matched pixels.
Outputs: checks/drawings_work/cells_d05.csv, checks/drawings_d05_legend_key.csv, checks/drawings_d05_class_counts.csv,
         checks/drawings_d05_overlay.png, checks/drawings_d05_log.txt
Run: D:/anaconda3/python.exe -X utf8 -I scripts/26_d05_current_structures.py
"""
import os, json, importlib.util
import numpy as np
import pandas as pd
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("drawings_lib", os.path.join(HERE, "drawings_lib.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
TOL = 12
log = []
im, meta = L.load_mosaic("D05_Image_3")
d = L.load_vector("D05")
P = np.array(json.load(open(os.path.join(L.CHK, "drawings_registration_arup.json")))["frame_1to3000"]["matrix"])
g = L.grid()

# "Cooling water underground pipes" is a hatch symbol: its legend patch is a light grey (225,225,225) background under
# black stripes, and that grey also matches the washed-out aerial photograph -> left out (see module docstring)
SKIP = ("Site boundary", "Cooling water underground pipes")
sw = [s for s in L.legend_swatches(d) if s["label"] not in SKIP]
log.append("legend patches not used: " + ", ".join(SKIP))
# merge legend colours that are closer than 2*TOL
groups = []
for s in sw:
    for G in groups:
        if any(max(abs(a - b) for a, b in zip(s["rgb"], t["rgb"])) < 2 * TOL for t in G):
            G.append(s); break
    else:
        groups.append([s])
rows = []
for k, G in enumerate(groups, 1):
    for s in G:
        rows.append(dict(source="PRA_002.pdf p3 (Drawing 5) vector legend", class_id=k, class_label=" | ".join(t["label"] for t in G),
                         legend_entry=s["label"], legend_R=s["rgb"][0], legend_G=s["rgb"][1], legend_B=s["rgb"][2]))
K = pd.DataFrame(rows)
K.to_csv(os.path.join(L.CHK, "drawings_d05_legend_key.csv"), index=False)
log.append(K.drop(columns="source").to_string(index=False))
heads = [t["s"] for t in d["texts"] if t["font"] == "/ArialMT" and abs(t["m"][0] - 7.92) < 0.01 and t["x"] > 830 and t["y"] > 560]
log.append("legend text runs (vector): " + " ; ".join(heads))

cx, cy = L.bng_to_px(meta, P, g.easting.to_numpy(), g.northing.to_numpy())
c0, c1, r0, r1 = int(cx.min()) - 40, int(cx.max()) + 40, int(cy.min()) - 40, int(cy.max()) + 40
sub = im[r0:r1, c0:c1].astype(np.int16)
best = np.full(sub.shape[:2], 999, np.int16); cls = np.zeros(sub.shape[:2], np.uint8)
for _, r in K.iterrows():
    dist = np.abs(sub - np.array([r.legend_R, r.legend_G, r.legend_B], np.int16)).max(2)
    upd = dist < best
    best[upd] = dist[upd]; cls[upd] = r.class_id
cls[best > TOL] = 0
clean = np.zeros_like(cls)
for k in range(1, len(groups) + 1):
    clean[ndi.binary_opening(cls == k, structure=np.ones((3, 3), bool))] = k
cls = clean
E, N = L.pixel_bng(meta, P, im.shape[:2])
idx = L.pixel_cell_index(E[r0:r1, c0:c1], N[r0:r1, c0:c1], g)
cnt = L.cell_counts(idx, cls, len(groups) + 1, len(g))
tot = cnt.sum(1); assert tot.min() > 0
names = np.array(["none"] + [" | ".join(t["label"] for t in G) for G in groups])
frac = cnt[:, 1:].sum(1) / tot
lab = np.where(frac >= 0.5, names[1 + cnt[:, 1:].argmax(1)], "none")
pd.DataFrame(dict(cell_id=g.cell_id, d5_structure=lab, d5_structure_frac=np.round(frac, 3))).to_csv(os.path.join(L.WORK, "cells_d05.csv"), index=False)
cc = pd.DataFrame(dict(class_label=names, pixels_in_grid=cnt.sum(0), cells_majority=[int((lab == n).sum()) for n in names]))
cc["area_ha_from_pixels"] = (cc.pixels_in_grid / tot.sum() * len(g) * 25 / 1e4).round(3)
cc.to_csv(os.path.join(L.CHK, "drawings_d05_class_counts.csv"), index=False)
log.append(cc.to_string(index=False))
to_px = lambda E_, N_: L.bng_to_px(meta, P, E_, N_)
short = {n: (n[:38] + "..") if len(n) > 40 else n for n in names}
L.overlay(im, to_px, g, pd.Series(lab).map(short), os.path.join(L.CHK, "drawings_d05_overlay.png"), "Drawing 5: cell class outlines (majority)",
          holes=L.holes(), boundary=L.boundary_bng(), scale=0.6)
open(os.path.join(L.CHK, "drawings_d05_log.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
print("\n".join(log))
