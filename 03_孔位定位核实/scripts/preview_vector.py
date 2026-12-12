"""Draw the vector content (paths, text runs) exported by 04_export_vectors.py, optionally over the raster mosaic.
Visual inspection aid only.  Usage: D:/anaconda3/python.exe scripts/preview_vector.py TAG out.png [x0 y0 x1 y1] [--mosaic NAME] [--dpi N] [--notext]
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection, LineCollection
from PIL import Image
import rasterlib as RL

def col(c, default=(0, 0, 0)):
    if not c:
        return default
    if len(c) == 1:
        return (c[0],) * 3
    if len(c) == 3:
        return tuple(c)
    if len(c) == 4:
        cc, m, y, k = c
        return ((1 - cc) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k))
    return default

def main():
    a = sys.argv[1:]
    tag, out = a[0], a[1]
    nums = [float(v) for v in a[2:6]] if len(a) >= 6 and not a[2].startswith("--") else None
    mos = a[a.index("--mosaic") + 1] if "--mosaic" in a else None
    dpi = int(a[a.index("--dpi") + 1]) if "--dpi" in a else 150
    d = json.load(open(os.path.join(RL.ROOT, "work", "vector", tag + ".json"), encoding="utf-8"))
    mb = d["mediabox"]
    x0, y0, x1, y1 = nums or (mb[0], mb[1], mb[2], mb[3])
    fig = plt.figure(figsize=((x1 - x0) / 72, (y1 - y0) / 72), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off")
    if mos:
        im, meta = RL.load_mosaic(mos)
        top = meta["strips"][0]["top_pt"]; last = meta["strips"][-1]
        bot = last["top_pt"] - last["height_pt"]
        ax.imshow(im.astype(np.uint8), extent=[meta["x0_pt"], meta["x0_pt"] + meta["width_pt"], bot, top], aspect="auto", zorder=0)
    for p in d["paths"]:
        b = p["bbox"]
        if b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1:
            continue
        for sp in p["sub"]:
            if len(sp) < 2:
                continue
            xy = np.array(sp)
            if p["op"] in ("f", "F", "f*", "B", "B*", "b", "b*"):
                ax.fill(xy[:, 0], xy[:, 1], color=col(p["fill"]), lw=0, zorder=2)
            if p["op"] in ("S", "s", "B", "B*", "b", "b*"):
                ax.plot(xy[:, 0], xy[:, 1], color=col(p["stroke"]), lw=max(p["lw"], 0.2) * dpi / 72 * 0.6, zorder=3)
    if "--notext" not in a:
        for t in d["texts"]:
            if not (x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1):
                continue
            m = t["m"]; size = (m[2] ** 2 + m[3] ** 2) ** 0.5
            rot = np.degrees(np.arctan2(m[1], m[0]))
            if t["font"] and "ESRI" in t["font"]:
                ax.plot(t["x"], t["y"], "+", color="magenta", ms=4, zorder=5)
                continue
            ax.text(t["x"], t["y"], t["s"], fontsize=size * 0.95, rotation=rot, rotation_mode="anchor",
                    va="baseline", ha="left", color=col(t["fill"]), zorder=4)
    fig.savefig(out, dpi=dpi)
    print(out, Image.open(out).size)

main()
