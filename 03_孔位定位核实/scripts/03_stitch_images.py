"""Rebuild page rasters from the dumped image XObjects at their native pixel size (no resampling).
For the ArcMap exports the map frame is cut into horizontal strips (each strip stored bottom-up and placed with a
negative y scale); strips are flipped and pasted back in page order.
Writes work/mosaic/<name>.png and <name>.json with the exact per-strip pixel->page-point mapping taken from the
placement matrices (see rasterlib.px_to_pt).
Run with the anaconda interpreter (PIL, numpy):  D:/anaconda3/python.exe scripts/03_stitch_images.py
"""
import os, json, sys
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG = os.path.join(ROOT, "work", "images")
OUT = os.path.join(ROOT, "work", "mosaic")
os.makedirs(OUT, exist_ok=True)

def load(d, rec):
    p = os.path.join(d, rec["file"])
    if rec["file"].endswith(".jpg"):
        return Image.open(p).convert("RGB")
    raw = open(p, "rb").read()
    w, h = rec["w"], rec["h"]
    cs = rec["colorspace"]
    if cs.startswith("Indexed"):
        lut = open(os.path.join(d, rec["name"] + ".lut"), "rb").read()
        im = Image.frombytes("P", (w, h), raw[: w * h])
        im.putpalette(lut[:768])
        return im.convert("RGB")
    if cs == "/DeviceRGB":
        return Image.frombytes("RGB", (w, h), raw[: w * h * 3])
    if cs == "/DeviceGray":
        return Image.frombytes("L", (w, h), raw[: w * h]).convert("RGB")
    raise ValueError(cs)

def main(only=None):
    for tag in sorted(os.listdir(IMG)):
        if only and tag not in only:
            continue
        d = os.path.join(IMG, tag)
        meta = json.load(open(os.path.join(d, "placements.json"), encoding="utf-8"))
        groups = {}
        for r in meta["images"]:
            a, b, c, dd, e, f = r["ctm"]
            if abs(b) > 1e-6 or abs(c) > 1e-6:
                continue  # rotated placements are not used anywhere in this study
            groups.setdefault((r["w"], round(a, 3), round(e, 2)), []).append(r)
        for key, rs in groups.items():
            top = lambda r: max(r["ctm"][5], r["ctm"][5] + r["ctm"][3])
            rs = sorted(rs, key=lambda r: -top(r))
            W_ = rs[0]["w"]; H_ = sum(r["h"] for r in rs)
            if W_ * H_ < 5000:
                continue
            mos = Image.new("RGB", (W_, H_)); y = 0; strips = []
            for r in rs:
                im = load(d, r)
                if r["ctm"][3] < 0:
                    im = ImageOps.flip(im)
                mos.paste(im, (0, y))
                strips.append(dict(name=r["name"], row0=y, rows=r["h"], top_pt=top(r), height_pt=abs(r["ctm"][3])))
                y += r["h"]
            name = f"{tag}_{rs[0]['name']}"
            mos.save(os.path.join(OUT, name + ".png"))
            json.dump(dict(tag=tag, source_pdf=meta["file"], page=meta["page"], mediabox=meta["mediabox"],
                           width_px=W_, height_px=H_, x0_pt=rs[0]["ctm"][4], width_pt=rs[0]["ctm"][0], strips=strips),
                      open(os.path.join(OUT, name + ".json"), "w"), indent=1)
            print(name, W_, H_, len(strips), "strips")

if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
