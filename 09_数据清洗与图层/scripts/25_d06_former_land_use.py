"""25  Arup Drawing 6 "Potential sources related to former land uses" (PRA_002.pdf p4, 1:4,250) -> cells.
Optional cross-check of the hatch on Drawing 7 "Numbered sources" (PRA_003.pdf p1, 1:3,000), which redraws it.

All map features are in the raster map frame (lossless image); the legend is vector.
  (a) historic land-use tints: the tints on the map have the hue and saturation (S = 1 - min/max) of their legend
      patch (the brightness changes where a grey railway casing lies over the tint).  A pixel takes legend class k
      when |hue - hue_k| <= HUE_TOL and |S - S_k| <= SAT_TOL.  The key is read from the vector legend, not typed.
      Legend entries with an identical patch colour are merged into one class (label joined with " | ").
  (b) "Infilled land": black cross-hatch.  Hatch pixels = neutral darkening against the local background, kept
      only where they form straight runs at +45 or -45 degrees; the area between the hatch lines is filled
      (closing, radius CLOSE_PX); a pixel is "infilled" where both hatch directions are present.
  (c) historic railway lines 1916, 1939, 1966: pixels with the hue/saturation of the legend line colour.
      1897 (grey line) is NOT extracted: it cannot be told apart from hatch and basemap linework by colour.

Cell rules: land use = most frequent class if tinted pixels are at least half of the cell, else "none";
infilled = 1 if at least half of the cell's pixels are inside the filled hatch area; railway year flag = 1 if the
cell holds at least RAIL_MIN_M2 of line pixels.

Outputs: checks/drawings_work/cells_d06.csv, checks/drawings_d06_legend_key.csv, checks/drawings_d06_class_counts.csv,
         checks/drawings_d06_log.txt, checks/drawings_d06_overlay_landuse.png, checks/drawings_d06_overlay_infilled.png,
         checks/drawings_d06_overlay_railway.png, checks/drawings_d07_overlay_infilled.png
Run: D:/anaconda3/python.exe -X utf8 -I scripts/25_d06_former_land_use.py
"""
import os, json, colorsys, importlib.util
import numpy as np
import pandas as pd
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("drawings_lib", os.path.join(HERE, "drawings_lib.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)

HUE_TOL, SAT_TOL = 10.0, 0.035
LINE_SAT_TOL = 0.07
CLOSE_PX, OPEN_PX, RUN_PX = 18, 6, 9            # hatch: closing radius, opening radius, minimum straight run (pixels;
#                                                 the hatch is drawn in page units: lines 27 px apart on both drawings)
RAIL_MIN_M2 = 1.0
HATCH_ANY_PX = 12
log = []
reg = json.load(open(os.path.join(L.CHK, "drawings_registration_arup.json")))
g = L.grid()
B = L.boundary_bng()


def hs(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(np.array(rgb) / 255.0))
    return h * 360, s


def close_r(m, r):
    """Euclidean closing with a disk of radius r (distance transforms)."""
    dil = ndi.distance_transform_edt(~m) <= r
    return ndi.distance_transform_edt(dil) > r


def open_r(m, r):
    ero = ndi.distance_transform_edt(m) > r
    return ndi.distance_transform_edt(~ero) <= r


def hatch_area(im):
    """Filled area of the black cross-hatch (see module docstring)."""
    a = im.astype(np.float32)
    bg = np.stack([ndi.maximum_filter(a[..., k], size=9) for k in range(3)], -1)
    ratio = a / np.maximum(bg, 1)
    dark = (ratio.mean(2) < 0.85) & ((ratio.max(2) - ratio.min(2)) < 0.08)
    A = ndi.binary_opening(dark, structure=np.eye(RUN_PX, dtype=bool)[::-1])        # "/" runs
    Bm = ndi.binary_opening(dark, structure=np.eye(RUN_PX, dtype=bool))            # "\" runs
    area = open_r(close_r(A, CLOSE_PX) & close_r(Bm, CLOSE_PX), OPEN_PX)
    return area, A, Bm


def crop_to_grid(im, meta, P, pad=120):
    cx, cy = L.bng_to_px(meta, P, g.easting.to_numpy(), g.northing.to_numpy())
    c0, c1 = max(int(cx.min()) - pad, 0), min(int(cx.max()) + pad, im.shape[1])
    r0, r1 = max(int(cy.min()) - pad, 0), min(int(cy.max()) + pad, im.shape[0])
    return (r0, r1, c0, c1)


def cells_from(mask_or_cls, n_class, meta, P, box, shape):
    r0, r1, c0, c1 = box
    E, N = L.pixel_bng(meta, P, shape)
    idx = L.pixel_cell_index(E[r0:r1, c0:c1], N[r0:r1, c0:c1], g)
    return L.cell_counts(idx, mask_or_cls.astype(np.int64), n_class, len(g))


# =============================================================== Drawing 6
im, meta = L.load_mosaic("D06_Image_3")
d = L.load_vector("D06")
P = np.array(reg["frame_1to4250"]["matrix"])
px_m = meta["width_pt"] / meta["width_px"] * float(np.hypot(*P[0]))
log.append("Drawing 6 pixel size %.3f m" % px_m)
box = crop_to_grid(im, meta, P)
r0, r1, c0, c1 = box
sub = im[r0:r1, c0:c1]

# ---- legend key from the vector layer
sw = L.legend_swatches(d)
key = {}
for s in sw:
    key.setdefault(s["rgb"], []).append(s["label"])
rows = []
for rgb, labels in key.items():
    h, s_ = hs(rgb)
    rows.append(dict(class_label=" | ".join(labels), legend_R=rgb[0], legend_G=rgb[1], legend_B=rgb[2], hue_deg=round(h, 1), sat=round(s_, 3), kind="land-use tint"))
lines = {}
for p in d["paths"]:           # legend line samples: 2-point strokes right of x=1000 with a coloured stroke
    if p["op"] == "S" and p["n_pts"] == 2 and p["bbox"][0] > 1000 and p["stroke"] and len(p["stroke"]) == 3 and abs(p["lw"] - 0.54) < 0.01 \
            and abs(p["bbox"][3] - p["bbox"][1]) < 0.01:
        y = p["bbox"][1]
        t = [t for t in d["texts"] if t["x"] > p["bbox"][2] and t["x"] - p["bbox"][2] < 15 and abs(t["y"] + 2.8 - y) < 3]
        if t:
            lines[t[0]["s"].strip()] = tuple(int(round(v * 255)) for v in p["stroke"])
head = [t["s"] for t in d["texts"] if t["s"].strip() in ("Historic railway lines", "Historic land use on site*", "Dagenham breach boundary", "Infilled land")
        or t["s"].startswith("*From") or t["s"].strip() == "1864."]
log.append("legend headings / notes (vector text): " + " ; ".join(head))
for yr, rgb in lines.items():
    h, s_ = hs(rgb)
    rows.append(dict(class_label="Historic railway lines " + yr, legend_R=rgb[0], legend_G=rgb[1], legend_B=rgb[2], hue_deg=round(h, 1), sat=round(s_, 3), kind="railway line"))
K = pd.DataFrame(rows)
K.insert(0, "source", "PRA_002.pdf p4 (Drawing 6) vector legend")
K.to_csv(os.path.join(L.CHK, "drawings_d06_legend_key.csv"), index=False)
log.append(K.drop(columns="source").to_string(index=False))

# ---- (a) land-use tints
h, s_, v = L.hsv(sub)
T = K[K.kind == "land-use tint"].reset_index(drop=True)
cls = np.zeros(sub.shape[:2], np.uint8)
for i, r in T.iterrows():
    dh = np.abs(((h - r.hue_deg + 180) % 360) - 180)
    cls[(dh <= HUE_TOL) & (np.abs(s_ - r.sat) <= SAT_TOL) & (cls == 0)] = i + 1
cnt = cells_from(cls, len(T) + 1, meta, P, box, im.shape[:2])
tot = cnt.sum(1); assert tot.min() > 0
tint = cnt[:, 1:].sum(1)
names = np.array(["none"] + list(T.class_label))
land = np.where(tint >= 0.5 * tot, names[1 + cnt[:, 1:].argmax(1)], "none")
# pixels that are tinted (saturation above the basemap) but match no legend class
E, N = L.pixel_bng(meta, P, im.shape[:2]); idx = L.pixel_cell_index(E[r0:r1, c0:c1], N[r0:r1, c0:c1], g)
ing = idx >= 0
log.append("pixels in grid: %d ; matched to a land-use legend class: %d (%.1f %%)" % (ing.sum(), (cls[ing] > 0).sum(), 100 * (cls[ing] > 0).mean()))

# ---- (c) railway lines by colour
rail = {}
for _, r in K[K.kind == "railway line"].iterrows():
    yr = r.class_label.split()[-1]
    if r.sat < 0.05:
        log.append("railway %s: legend line is grey (S %.2f) -> not extracted" % (yr, r.sat))
        continue
    dh = np.abs(((h - r.hue_deg + 180) % 360) - 180)
    m = (dh <= HUE_TOL) & (np.abs(s_ - r.sat) <= LINE_SAT_TOL) & (cls == 0)
    c2 = cells_from(m, 2, meta, P, box, im.shape[:2])[:, 1]
    rail[yr] = (c2 * px_m * px_m >= RAIL_MIN_M2).astype(int)
    log.append("railway %s: line pixels in grid %d ; cells flagged %d" % (yr, c2.sum(), rail[yr].sum()))

# ---- (b) infilled land
area, runA, runB = hatch_area(sub)
c3 = cells_from(area, 2, meta, P, box, im.shape[:2])
inf_frac = c3[:, 1] / c3.sum(1)
infilled = (inf_frac >= 0.5).astype(int)
# hatched strips narrower than a cell (drawn as a row of clipped crosses) do not survive the area filling; they are
# kept as a second flag: the cell holds straight hatch runs of BOTH directions (at least HATCH_ANY_PX pixels each)
nA = cells_from(runA, 2, meta, P, box, im.shape[:2])[:, 1]; nB = cells_from(runB, 2, meta, P, box, im.shape[:2])[:, 1]
hatch_runs = (nA >= HATCH_ANY_PX) & (nB >= HATCH_ANY_PX)
hatch_any = (hatch_runs | (infilled == 1) | (inf_frac >= 0.05)).astype(int)       # any mapped hatch in the cell
log.append("infilled land (Drawing 6): cells with >= 50 %% hatch area: %d ; cells with any hatch area (>= 5 %%): %d ; cells holding hatch runs of both directions: %d ; d6_hatch_any (any of the three): %d (outside the >= 50 %% cells: %d)"
           % (infilled.sum(), (inf_frac >= 0.05).sum(), hatch_runs.sum(), hatch_any.sum(), ((hatch_any == 1) & (infilled == 0)).sum()))

out = pd.DataFrame(dict(cell_id=g.cell_id, d6_landuse=land, d6_landuse_tint_frac=np.round(tint / tot, 3),
                        d6_infilled=infilled, d6_infilled_frac=np.round(inf_frac, 3), d6_hatch_any=hatch_any))
for yr in sorted(rail):
    out["d6_rail_%s" % yr] = rail[yr]

# =============================================================== Drawing 7 cross-check of the hatch
im7, meta7 = L.load_mosaic("D07_Image_3")
P7 = np.array(reg["frame_1to3000"]["matrix"])
px7 = meta7["width_pt"] / meta7["width_px"] * float(np.hypot(*P7[0]))
box7 = crop_to_grid(im7, meta7, P7)
sub7 = im7[box7[0]:box7[1], box7[2]:box7[3]]
area7, _, _ = hatch_area(sub7)
c7 = cells_from(area7, 2, meta7, P7, box7, im7.shape[:2])
f7 = c7[:, 1] / c7.sum(1)
inf7 = (f7 >= 0.5).astype(int)
out["d7_infilled_frac_check"] = np.round(f7, 3)
ct = pd.crosstab(pd.Series(infilled, name="d6_infilled"), pd.Series(inf7, name="d7_infilled"))
log.append("\nhatch cross-check, Drawing 6 (1:4,250, %.3f m/px) against Drawing 7 (1:3,000, %.3f m/px), same parameters in pixels:" % (px_m, px7))
log.append(ct.to_string())
log.append("cells that agree: %d of %d (%.2f %%); |fraction difference| > 0.25 in %d cells"
           % ((infilled == inf7).sum(), len(g), 100 * (infilled == inf7).mean(), (np.abs(f7 - inf_frac) > 0.25).sum()))
log.append("note: on Drawing 7 other symbols (source polygons, labels' callout lines) are drawn over part of the hatch.")
out.to_csv(os.path.join(L.WORK, "cells_d06.csv"), index=False)

# ---- class counts
cc = out.d6_landuse.value_counts().rename_axis("class").reset_index(name="cells")
cc.insert(0, "layer", "d6_landuse")
extra = [dict(layer="d6_infilled", **{"class": str(k), "cells": int((infilled == k).sum())}) for k in (0, 1)]
extra += [dict(layer="d6_hatch_any", **{"class": str(k), "cells": int((hatch_any == k).sum())}) for k in (0, 1)]
for yr in sorted(rail):
    extra += [dict(layer="d6_rail_%s" % yr, **{"class": str(k), "cells": int((rail[yr] == k).sum())}) for k in (0, 1)]
cc = pd.concat([cc, pd.DataFrame(extra)], ignore_index=True)
cc.to_csv(os.path.join(L.CHK, "drawings_d06_class_counts.csv"), index=False)
log.append("\n" + cc.to_string(index=False))

# ---- overlays
to_px = lambda E_, N_: L.bng_to_px(meta, P, E_, N_)
H = L.holes()
short = {n: n.split(" | ")[0][:34] + (" |.." if " | " in n else "") for n in names}
L.overlay(im, to_px, g, pd.Series(land).map(short), os.path.join(L.CHK, "drawings_d06_overlay_landuse.png"), "Drawing 6 land use: cell class outlines",
          holes=H, boundary=B, scale=0.8)
L.overlay(im, to_px, g, pd.Series(infilled + 2 * ((hatch_any == 1) & (infilled == 0))).map({1: "infilled >= 50 % of cell", 2: "some hatch (<50 % or strips)", 0: "none"}),
          os.path.join(L.CHK, "drawings_d06_overlay_infilled.png"), "Drawing 6 infilled land (cross-hatch)", holes=H, boundary=B, scale=0.8)
lab = np.array(["none"] * len(g), object)
for yr in sorted(rail):
    lab = np.where(rail[yr] == 1, np.where(lab == "none", yr, lab + "+" + yr), lab)
L.overlay(im, to_px, g, pd.Series(lab), os.path.join(L.CHK, "drawings_d06_overlay_railway.png"), "Drawing 6 railway line colours per cell", boundary=B, scale=0.8)
to_px7 = lambda E_, N_: L.bng_to_px(meta7, P7, E_, N_)
L.overlay(im7, to_px7, g, pd.Series(inf7).map({1: "infilled land", 0: "none"}), os.path.join(L.CHK, "drawings_d07_overlay_infilled.png"),
          "Drawing 7 hatch (cross-check only)", holes=H, boundary=B, scale=0.6)
open(os.path.join(L.CHK, "drawings_d06_log.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
print("\n".join(log))
