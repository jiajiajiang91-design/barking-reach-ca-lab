""""Site zones" drawing (Seg004 p8, 1:2,500): raster map frame with the zone tints, the hole symbols and labels.
  1. detect symbols, match to Route D by geometry, fit page->BNG (registration + residuals);
  2. write annotated tiles for a SECOND, independent reading of the hole labels (different label placement than Drawing 4);
  3. sample the zone tint around every Route D symbol -> zone membership per symbol.
Outputs: checks/zones_fit_summary.json, checks/zones_vs_routeD.csv, checks/label_tiles/ZONES_tile_*.png,
         work/zones_colour_samples.csv
Run:  D:/anaconda3/python.exe scripts/14_zones_drawing.py
"""
import os, json, colorsys, importlib.util
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import rasterlib as RL

ROOT = RL.ROOT
spec = importlib.util.spec_from_file_location("rc", os.path.join(RL.HERE, "08_routeC_raster_symbols.py"))
rc = importlib.util.module_from_spec(spec); spec.loader.exec_module(rc)

V = pd.read_csv(os.path.join(ROOT, "work", "routeD_symbols.csv"))
D, meta = RL.detect_symbols("ZONES_Image_3")
j, ok, dmin, t0 = rc.match_and_fit(D, V, tol_m=3.0, scale_denominator=2500)
M = D[ok].copy(); M["sym_id"] = V.sym_id.to_numpy()[j[ok]]
M = M.drop_duplicates("sym_id")
src = M[["x_pt", "y_pt"]].to_numpy(); dst = V.set_index("sym_id").loc[M.sym_id, ["easting", "northing"]].to_numpy()
P, res = RL.fit_similarity(src, dst)
e = np.hypot(*res.T)
px_m = meta["width_pt"] / meta["width_px"] * np.hypot(*P[0])
summ = dict(n_detected=int(len(D)), n_matched=int(len(M)), n_routeD=int(len(V)), rmse_m=RL.rmse(res), p95_m=float(np.percentile(e, 95)),
            max_m=float(e.max()), scale_m_per_pt=float(np.hypot(*P[0])), scale_nominal_1to2500=2500 * 0.0254 / 72,
            rotation_deg=float(np.degrees(np.arctan2(P[0, 1], P[0, 0]))), pixel_size_m=float(px_m), matrix=P.tolist(),
            unmatched_detections=D[~ok][["cls", "col", "row", "area"]].round(1).to_dict("records"))
json.dump(summ, open(os.path.join(ROOT, "checks", "zones_fit_summary.json"), "w"), indent=1)
print({k: v for k, v in summ.items() if k not in ("matrix",)})
M["dE"], M["dN"], M["d_m"] = res[:, 0], res[:, 1], e
M[["sym_id", "cls", "col", "row", "dE", "dN", "d_m"]].sort_values("sym_id").round(3).to_csv(os.path.join(ROOT, "checks", "zones_vs_routeD.csv"), index=False)

# project all Route D symbols into the raster
pts = RL.apply_affine(RL.invert_affine(P), V[["easting", "northing"]].to_numpy())
col, row = RL.pt_to_px(meta, pts[:, 0], pts[:, 1])
im, _ = RL.load_mosaic("ZONES_Image_3")

# ---- tiles for the second label reading
Z = 4
big = Image.fromarray(im.astype(np.uint8)).resize((im.shape[1] * Z, im.shape[0] * Z), Image.BICUBIC)
dr = ImageDraw.Draw(big); font = ImageFont.truetype("arialbd.ttf", 18)
for s, c, r in zip(V.sym_id, col, row):
    x, y = c * Z, r * Z
    dr.ellipse([x - 26, y - 26, x + 26, y + 26], outline=(0, 0, 255), width=2)
    dr.text((x - 26, y + 26), s, font=font, fill=(0, 0, 255), stroke_width=2, stroke_fill=(255, 255, 255))
c0, c1 = int(col.min()) - 40, int(col.max()) + 90
r0, r1 = int(row.min()) - 40, int(row.max()) + 40
nrow, ncol = 4, 2
hs = (r1 - r0) / nrow; ws = (c1 - c0) / ncol
out = os.path.join(ROOT, "checks", "label_tiles")
for a in range(nrow):
    for b in range(ncol):
        box = (int((c0 + b * ws - 12) * Z), int((r0 + a * hs - 12) * Z), int((c0 + (b + 1) * ws + 12) * Z), int((r0 + (a + 1) * hs + 12) * Z))
        big.crop(box).save(os.path.join(out, f"ZONES_tile_r{a}c{b}.png"))

# ---- zone tint around each symbol: median colour of an annulus (8-16 px), ignoring dark pixels (text, hatching, symbols)
rows = []
yy, xx = np.mgrid[-16:17, -16:17]; ring = (np.hypot(xx, yy) >= 8) & (np.hypot(xx, yy) <= 16)
for s, c, r in zip(V.sym_id, col, row):
    ci, ri = int(round(c - 0.5)), int(round(r - 0.5))
    win = im[ri - 16:ri + 17, ci - 16:ci + 17].astype(float)
    px = win[ring]
    px = px[(px.max(1) > 150) & ((px.max(1) - px.min(1)) < 110)]      # drop text/hatch/symbol pixels
    med = np.median(px, 0)
    h, l, sat = colorsys.rgb_to_hls(*(med / 255))
    rows.append(dict(sym_id=s, n_px=len(px), R=med[0], G=med[1], B=med[2], hue_deg=h * 360, sat=sat))
Zc = pd.DataFrame(rows)
Zc.round(2).to_csv(os.path.join(ROOT, "work", "zones_colour_samples.csv"), index=False)
print(Zc.hue_deg.round(0).value_counts(bins=[0, 20, 40, 60, 80, 100, 140, 180, 220, 260, 300, 340, 360]).sort_index())
