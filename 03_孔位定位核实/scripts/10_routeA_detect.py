"""Route A, step 1.  Groundwater-level contour plots (Seg004 pp66-67, Seg005 pp1-7): each page holds a raster
screenshot of a plot with easting/northing axes.  Detect, by pixel analysis only:
  - the left and bottom axis lines and the tick marks on them (pixel positions),
  - the borehole dots inside the plot (pixel centroids).
Tick VALUES and borehole LABELS are raster text; they are supplied by data_input/routeA_ticks.csv and
data_input/routeA_labels_reference.csv (read by eye, see README).
Outputs: work/routeA_ticks_detected.csv, work/routeA_dots_detected.csv, checks/routeA_overlays/*.png
Run:  D:/anaconda3/python.exe scripts/10_routeA_detect.py
"""
import os, glob, json
import numpy as np
import pandas as pd
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
import rasterlib as RL

ROOT = RL.ROOT
OUT = os.path.join(ROOT, "checks", "routeA_overlays"); os.makedirs(OUT, exist_ok=True)

def clusters(idx):
    idx = np.asarray(idx); out = []
    if len(idx) == 0:
        return out
    s = idx[0]; p = idx[0]
    for v in idx[1:]:
        if v != p + 1:
            out.append((s, p)); s = v
        p = v
    out.append((s, p))
    return out

ticks, dots = [], []
for path in sorted(glob.glob(os.path.join(RL.MOS, "CONT_*.png"))):
    name = os.path.basename(path)[:-4]
    im = np.asarray(Image.open(path).convert("RGB")).astype(int)
    H, W = im.shape[:2]
    blue = (abs(im[..., 0] - 173) < 12) & (abs(im[..., 1] - 216) < 12) & (abs(im[..., 2] - 230) < 12)   # plot fill "lightblue"
    if blue.mean() < 0.05:
        continue                      # not a contour plot (hydrograph chart, logo)
    dark = (im.max(2) < 110)
    colsum = dark.sum(0); rowsum = dark.sum(1)
    ax_col = int(np.argmax(colsum[: W // 3] >= 0.6 * H))          # first long vertical line from the left
    ax_row = int(H - 1 - np.argmax(rowsum[::-1] >= 0.6 * W))       # last long horizontal line from the top
    # y ticks: dark runs in the 5 columns left of the axis line; x ticks: in the 5 rows below the axis line
    yt = clusters(np.nonzero(dark[:, ax_col - 5:ax_col].sum(1) >= 4)[0])
    xt = clusters(np.nonzero(dark[ax_row + 1:ax_row + 6, :].sum(0) >= 4)[0])
    for k, (a, b) in enumerate(yt):
        ticks.append(dict(image=name, axis="N", k=k, pix=(a + b + 1) / 2, thickness=b - a + 1))
    for k, (a, b) in enumerate(xt):
        ticks.append(dict(image=name, axis="E", k=k, pix=(a + b + 1) / 2, thickness=b - a + 1))
    # borehole dots: compact dark components inside the plot box
    inner = np.zeros_like(dark); inner[:ax_row - 1, ax_col + 2:] = True
    lab, n = ndi.label(dark & inner)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        m = lab[sl] == i; area = int(m.sum())
        if 3 <= h <= 6 and 3 <= w <= 6 and abs(h - w) <= 1 and area >= 0.7 * h * w and area >= 9:
            # weighted centroid with darkness as weight
            sub = 255 - im[sl].mean(2); sub = sub * m
            rr, cc = np.mgrid[sl[0].start:sl[0].stop, sl[1].start:sl[1].stop]
            dots.append(dict(image=name, col=float((sub * (cc + 0.5)).sum() / sub.sum()), row=float((sub * (rr + 0.5)).sum() / sub.sum()),
                             area=area, w=w, h=h))
    # overlay for visual check (2x)
    big = Image.open(path).convert("RGB").resize((W * 2, H * 2), Image.NEAREST); dr = ImageDraw.Draw(big)
    dr.line([ax_col * 2, 0, ax_col * 2, H * 2], fill=(255, 0, 0)); dr.line([0, ax_row * 2, W * 2, ax_row * 2], fill=(255, 0, 0))
    for t in ticks:
        if t["image"] != name: continue
        if t["axis"] == "N": dr.line([ax_col * 2 - 30, t["pix"] * 2, ax_col * 2, t["pix"] * 2], fill=(255, 0, 255))
        else: dr.line([t["pix"] * 2, ax_row * 2, t["pix"] * 2, ax_row * 2 + 30], fill=(255, 0, 255))
    for d in dots:
        if d["image"] != name: continue
        dr.ellipse([d["col"] * 2 - 9, d["row"] * 2 - 9, d["col"] * 2 + 9, d["row"] * 2 + 9], outline=(255, 0, 255))
    big.save(os.path.join(OUT, name + "_detect.png"))
    print(name, W, H, "axis col/row", ax_col, ax_row, "N ticks", len(yt), "E ticks", len(xt), "dots", sum(d["image"] == name for d in dots))
pd.DataFrame(ticks).to_csv(os.path.join(ROOT, "work", "routeA_ticks_detected.csv"), index=False)
pd.DataFrame(dots).round(3).to_csv(os.path.join(ROOT, "work", "routeA_dots_detected.csv"), index=False)
