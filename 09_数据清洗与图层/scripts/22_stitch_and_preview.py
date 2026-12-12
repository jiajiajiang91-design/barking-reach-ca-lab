"""22  Rebuild the map-frame rasters of the Arup drawings and convert the Balfour Beatty scans to PNG.

  checks/drawings_work/mosaic/<tag>_<image>.png + .json   Arup map frames at native pixel size (exact strip mapping)
  checks/drawings_work/scan/<tag>.png                      scans of PRA_012 pp16-19 at native pixel size, unrotated
  checks/drawings_work/preview/<tag>_page.png              page preview: raster + vector paths + text (inspection only)

Run: D:/anaconda3/python.exe -X utf8 -I scripts/22_stitch_and_preview.py [tag ...]
"""
import os, sys, json, importlib.util
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("drawings_lib", os.path.join(HERE, "drawings_lib.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
spec = importlib.util.spec_from_file_location("ccitt_lib", os.path.join(HERE, "ccitt.py"))
G4 = importlib.util.module_from_spec(spec); spec.loader.exec_module(G4)

ARUP = ["D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10"]
SCANS = ["BB16", "BB17", "BB18", "BB19"]


def preview(tag, mos_name, dpi=150, text=True, out=None, box=None):
    d = L.load_vector(tag)
    mb = d["mediabox"]
    x0, y0, x1, y1 = box or mb
    fig = plt.figure(figsize=((x1 - x0) / 72, (y1 - y0) / 72), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off")
    if mos_name:
        im, meta = L.load_mosaic(mos_name)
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
                ax.fill(xy[:, 0], xy[:, 1], color=L.col3(p["fill"]), lw=0, zorder=2, alpha=0.6)
            if p["op"] in ("S", "s", "B", "B*", "b", "b*"):
                ax.plot(xy[:, 0], xy[:, 1], color=L.col3(p["stroke"]), lw=max(p["lw"], 0.2) * 0.6, zorder=3)
    if text:
        for t in d["texts"]:
            if not (x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1):
                continue
            m = t["m"]; size = (m[2] ** 2 + m[3] ** 2) ** 0.5
            rot = np.degrees(np.arctan2(m[1], m[0]))
            if t["font"] and "ESRI" in str(t["font"]):
                ax.plot(t["x"], t["y"], "+", color="magenta", ms=4, zorder=5)
                continue
            ax.text(t["x"], t["y"], t["s"], fontsize=size * 0.95, rotation=rot, rotation_mode="anchor",
                    va="baseline", ha="left", color=L.col3(t["fill"]), zorder=4)
    out = out or os.path.join(L.WORK, "preview", tag + "_page.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.savefig(out, dpi=dpi); plt.close(fig)
    return out


if __name__ == "__main__":
    only = set(sys.argv[1:])
    for tag in ARUP:
        if only and tag not in only:
            continue
        res = L.stitch(tag)
        print(tag, res)
        big = max(res, key=lambda r: r[1] * r[2])[0]
        print("  preview", preview(tag, big))
    os.makedirs(os.path.join(L.WORK, "scan"), exist_ok=True)
    for tag in SCANS:
        if only and tag not in only:
            continue
        d = os.path.join(L.WORK, "images", tag)
        meta = json.load(open(os.path.join(d, "placements.json"), encoding="utf-8"))
        r = meta["images"][0]
        if r["file"].endswith(".g4"):
            a, info = G4.decode_g4(open(os.path.join(d, r["file"]), "rb").read(), r["w"], r["h"])
            if r.get("black_is_1"):
                a = 255 - a
            im = Image.fromarray(a)
        else:
            info = {}
            im = Image.open(os.path.join(d, r["file"])).convert("L")
            a = np.asarray(im)
        im.save(os.path.join(L.WORK, "scan", tag + ".png"))
        print(tag, im.size, "black fraction %.3f" % float((a < 128).mean()), "rotate", meta["rotate"], info)
