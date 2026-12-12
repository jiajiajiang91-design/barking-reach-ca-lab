"""Annotated enlargements of the Drawing 4 raster for the label transcription step.
Each Route D vector symbol is projected into the Drawing 4 raster (inverse of the Route C similarity fit) and marked
with its sym_id (magenta).  The hole ID printed next to each symbol on the drawing was then read by eye from these
tiles and typed into data_input/label_transcription.csv (the only manual step of the workflow).
Outputs: checks/label_tiles/D04_tile_rXcY.png
Run:  D:/anaconda3/python.exe scripts/09_label_tiles.py
"""
import os, json
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import rasterlib as RL

ROOT = RL.ROOT
OUT = os.path.join(ROOT, "checks", "label_tiles"); os.makedirs(OUT, exist_ok=True)
Z = 3
V = pd.read_csv(os.path.join(ROOT, "work", "routeD_symbols.csv"))
fit = json.load(open(os.path.join(ROOT, "checks", "routeC_fit_summary.json")))
Pinv = RL.invert_affine(np.array(fit["similarity"]["matrix"]))
im, meta = RL.load_mosaic("D04_Image_3")
pts = RL.apply_affine(Pinv, V[["easting", "northing"]].to_numpy())
col, row = RL.pt_to_px(meta, pts[:, 0], pts[:, 1])
V["d04_col"], V["d04_row"] = col, row
V.round(3).to_csv(os.path.join(ROOT, "work", "routeD_symbols_in_d04_pixels.csv"), index=False)
font = ImageFont.truetype("arialbd.ttf", 20)
big = Image.fromarray(im.astype(np.uint8)).resize((im.shape[1] * Z, im.shape[0] * Z), Image.BICUBIC)
dr = ImageDraw.Draw(big)
for s, c, r in zip(V.sym_id, col, row):
    x, y = c * Z, r * Z
    dr.ellipse([x - 30, y - 30, x + 30, y + 30], outline=(255, 0, 255), width=2)
    dr.text((x - 30, y + 30), s, font=font, fill=(255, 0, 255), stroke_width=2, stroke_fill=(255, 255, 255))
W_, H_ = im.shape[1], im.shape[0]
xs = [(0, 640), (W_ - 640, W_)]
ys = [(0, 620), (567, 1187), (1134, 1754), (H_ - 620, H_)]
for ri, (y0, y1) in enumerate(ys):
    for ci, (x0, x1) in enumerate(xs):
        big.crop((x0 * Z, y0 * Z, x1 * Z, y1 * Z)).save(os.path.join(OUT, f"D04_tile_r{ri}c{ci}.png"))
print("tiles written to", OUT)
