"""Shared helpers for the 21* drawing-layer scripts (anaconda interpreter: numpy, pandas, PIL, scipy, matplotlib).
Raster/affine helpers come from 03_孔位定位核实/scripts/rasterlib.py (read only)."""
import os, sys, json
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
D_HOLES = os.path.join(BASE, "03_孔位定位核实")
D_BGS = os.path.join(BASE, "04_BGS钻孔核对")
D_GRID = os.path.join(BASE, "06_网格与起始状态")
sys.path.insert(0, os.path.join(D_HOLES, "scripts"))
import rasterlib as RL  # noqa: E402

WORK = os.path.join(ROOT, "checks", "drawings_work")
MOS = os.path.join(WORK, "mosaic")
CHK = os.path.join(ROOT, "checks")
INP = os.path.join(ROOT, "data_input")
Image.MAX_IMAGE_PIXELS = None


def load_mosaic(name):
    im = np.asarray(Image.open(os.path.join(MOS, name + ".png")).convert("RGB")).astype(np.int16)
    meta = json.load(open(os.path.join(MOS, name + ".json")))
    return im, meta


def load_vector(tag):
    return json.load(open(os.path.join(WORK, "vector", tag + ".json"), encoding="utf-8"))


def grid():
    return pd.read_csv(os.path.join(D_GRID, "data", "grid_cells.csv"))


def holes():
    return pd.read_csv(os.path.join(D_HOLES, "data", "holes_master.csv"))


def stitch(tag):
    """Rebuild the strip-cut map frame of an ArcMap export at native pixel size (same logic as 03_孔位定位核实/scripts/03_stitch_images.py)."""
    d = os.path.join(WORK, "images", tag)
    meta = json.load(open(os.path.join(d, "placements.json"), encoding="utf-8"))
    groups = {}
    for r in meta["images"]:
        a, b, c, dd, e, f = r["ctm"]
        if abs(b) > 1e-6 or abs(c) > 1e-6:
            continue
        groups.setdefault((r["w"], round(a, 3), round(e, 2)), []).append(r)
    out = []
    for key, rs in groups.items():
        top = lambda r: max(r["ctm"][5], r["ctm"][5] + r["ctm"][3])
        rs = sorted(rs, key=lambda r: -top(r))
        W_ = rs[0]["w"]; H_ = sum(r["h"] for r in rs)
        if W_ * H_ < 5000:
            continue
        mos = Image.new("RGB", (W_, H_)); y = 0; strips = []
        for r in rs:
            p = os.path.join(d, r["file"])
            if r["file"].endswith(".jpg"):
                im = Image.open(p).convert("RGB")
            elif r["colorspace"] == "/DeviceRGB":
                im = Image.frombytes("RGB", (r["w"], r["h"]), open(p, "rb").read()[: r["w"] * r["h"] * 3])
            elif r["colorspace"] == "/DeviceGray":
                im = Image.frombytes("L", (r["w"], r["h"]), open(p, "rb").read()[: r["w"] * r["h"]]).convert("RGB")
            else:
                raise ValueError(r["colorspace"])
            if r["ctm"][3] < 0:
                im = ImageOps.flip(im)
            mos.paste(im, (0, y))
            strips.append(dict(name=r["name"], row0=y, rows=r["h"], top_pt=top(r), height_pt=abs(r["ctm"][3])))
            y += r["h"]
        name = f"{tag}_{rs[0]['name']}"
        os.makedirs(MOS, exist_ok=True)
        mos.save(os.path.join(MOS, name + ".png"))
        json.dump(dict(tag=tag, source_pdf=meta["file"], page=meta["page"], mediabox=meta["mediabox"],
                       width_px=W_, height_px=H_, x0_pt=rs[0]["ctm"][4], width_pt=rs[0]["ctm"][0], strips=strips),
                  open(os.path.join(MOS, name + ".json"), "w"), indent=1)
        out.append((name, W_, H_, len(strips)))
    return out


def col3(c, default=(0, 0, 0)):
    """PDF colour operands -> RGB tuple in 0..1."""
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


def poly_mask_points(poly, x, y):
    """Even-odd point-in-polygon for arrays x, y; poly = list of rings [[x,y],...] (holes handled by even-odd)."""
    from matplotlib.path import Path
    inside = np.zeros(len(x), bool)
    pts = np.c_[x, y]
    for ring in poly:
        if len(ring) < 3:
            continue
        inside ^= Path(np.asarray(ring, float)).contains_points(pts)
    return inside


def ring_area(ring):
    a = np.asarray(ring, float)
    return 0.5 * float(np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]))


# ---------------------------------------------------------------- pixels -> grid cells
CELL = 5.0


def grid_frame(g):
    """Origin (SW corner of row 0 / col 0) of the 5 m grid, from the cell centres in grid_cells.csv."""
    e0 = float((g.easting - (g.col + 0.5) * CELL).iloc[0]); n0 = float((g.northing - (g.row + 0.5) * CELL).iloc[0])
    assert np.allclose(g.easting, e0 + (g.col + 0.5) * CELL) and np.allclose(g.northing, n0 + (g.row + 0.5) * CELL)
    return e0, n0


def pixel_bng(meta, P, shape):
    """BNG easting/northing of every pixel centre of a mosaic (exact strip mapping, then the page->BNG matrix P)."""
    H, W = shape
    x_pt, _ = RL.px_to_pt(meta, np.arange(W) + 0.5, np.zeros(W))
    _, y_pt = RL.px_to_pt(meta, np.zeros(H), np.arange(H) + 0.5)
    E = x_pt[None, :] * P[0, 0] + y_pt[:, None] * P[1, 0] + P[2, 0]
    N = x_pt[None, :] * P[0, 1] + y_pt[:, None] * P[1, 1] + P[2, 1]
    return E, N


def pixel_cell_index(E, N, g):
    """Index (row number in g) of the grid cell that holds each pixel, -1 outside the grid cells."""
    e0, n0 = grid_frame(g)
    nr, nc = int(g.row.max()) + 1, int(g.col.max()) + 1
    lut = np.full((nr, nc), -1, np.int32)
    lut[g.row.to_numpy(), g.col.to_numpy()] = np.arange(len(g))
    ci = np.floor((E - e0) / CELL).astype(np.int64); ri = np.floor((N - n0) / CELL).astype(np.int64)
    ok = (ci >= 0) & (ci < nc) & (ri >= 0) & (ri < nr)
    idx = np.full(E.shape, -1, np.int32)
    idx[ok] = lut[ri[ok], ci[ok]]
    return idx


def cell_counts(idx, cls, n_class, n_cells):
    """counts[cell, k] = number of pixels of class k (0..n_class-1) in the cell."""
    ok = idx >= 0
    flat = idx[ok].astype(np.int64) * n_class + cls[ok].astype(np.int64)
    return np.bincount(flat, minlength=n_cells * n_class).reshape(n_cells, n_class)


def bng_to_px(meta, P, E, N):
    pts = RL.apply_affine(RL.invert_affine(P), np.c_[E, N])
    return RL.pt_to_px(meta, pts[:, 0], pts[:, 1])


def overlay(im, to_px, g, values, out, title, palette=None, crop_pad=60, scale=0.5, holes=None, boundary=None,
            skip=("", "none", "0", "0.0", "False", "nan"), extra_points=None):
    """Verification overlay: source raster + outlines of the cells of each class (edges where the class changes) +
    hole positions + the registered site boundary.  to_px(E, N) -> (col, row) in raster pixels."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    e0, n0 = grid_frame(g)
    nr, nc = int(g.row.max()) + 2, int(g.col.max()) + 2
    lab = np.full((nr + 1, nc + 1), "", object)
    v = pd.Series(values).astype(str).to_numpy()
    lab[g.row.to_numpy() + 1, g.col.to_numpy() + 1] = v            # one cell of padding on every side
    classes = [c for c in pd.unique(v) if c not in skip]
    classes = sorted(classes, key=lambda s: (len(s), s))
    cmap = plt.get_cmap("tab10" if len(classes) <= 10 else "tab20")
    palette = palette or {c: cmap(i % cmap.N) for i, c in enumerate(classes)}
    cx, cy = to_px(g.easting.to_numpy(), g.northing.to_numpy())
    c0, c1 = max(int(cx.min()) - crop_pad, 0), min(int(cx.max()) + crop_pad, im.shape[1])
    r0, r1 = max(int(cy.min()) - crop_pad, 0), min(int(cy.max()) + crop_pad, im.shape[0])
    fig = plt.figure(figsize=((c1 - c0) * scale / 100, (r1 - r0) * scale / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(np.asarray(im[r0:r1, c0:c1]).astype(np.uint8), extent=[c0, c1, r1, r0], cmap="gray", vmin=0, vmax=255, interpolation="bilinear")
    for cl in classes:
        m = lab == cl
        segs = []
        rr, cc = np.nonzero(m)
        for r, c in zip(rr, cc):
            E0, N0 = e0 + (c - 1) * CELL, n0 + (r - 1) * CELL
            if lab[r, c - 1] != cl: segs.append(((E0, N0), (E0, N0 + CELL)))
            if lab[r, c + 1] != cl: segs.append(((E0 + CELL, N0), (E0 + CELL, N0 + CELL)))
            if lab[r - 1, c] != cl: segs.append(((E0, N0), (E0 + CELL, N0)))
            if lab[r + 1, c] != cl: segs.append(((E0, N0 + CELL), (E0 + CELL, N0 + CELL)))
        if not segs:
            continue
        s = np.array(segs).reshape(-1, 2)
        px, py = to_px(s[:, 0], s[:, 1])
        ax.add_collection(LineCollection(np.c_[px, py].reshape(-1, 2, 2), colors=[palette[cl]], linewidths=1.3))
        ax.plot([], [], color=palette[cl], lw=2, label=f"{cl} ({int(m.sum())} cells)")
    if boundary is not None:
        bx, by = to_px(boundary[:, 0], boundary[:, 1])
        ax.plot(np.r_[bx, bx[:1]], np.r_[by, by[:1]], color="red", lw=0.8, ls="--", label="site boundary (registered)")
    if holes is not None:
        hx, hy = to_px(holes.easting.to_numpy(), holes.northing.to_numpy())
        ax.plot(hx, hy, "+", color="blue", ms=5, mew=0.8, label="2019-21 holes (folder 03, data/holes_master.csv)")
    if extra_points is not None:
        for lbl, E, N, style in extra_points:
            ex, ey = to_px(np.asarray(E, float), np.asarray(N, float))
            ax.plot(ex, ey, **style, label=lbl)
    ax.set_xlim(c0, c1); ax.set_ylim(r1, r0); ax.axis("off")
    ax.legend(loc="upper left", fontsize=7, framealpha=0.85, title=title, title_fontsize=7)
    fig.savefig(out, dpi=100); plt.close(fig)
    return out


def boundary_bng():
    return pd.read_csv(os.path.join(CHK, "drawings_site_boundary_bng.csv"))[["easting", "northing"]].to_numpy()


def hsv(im):
    """Hue (deg), saturation (1-min/max), value (0..255) per pixel."""
    a = im.astype(np.float32)
    mx, mn = a.max(2), a.min(2)
    d = mx - mn + 1e-6
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, (mx - mn) / np.maximum(mx, 1), mx


def legend_swatches(d, x_text_gap=40):
    """Legend key read from the vector layer: filled 5-point rectangles (legend patches) and the text run that starts
    just right of each patch on the same line.  Returns list of dict(label, rgb, bbox)."""
    out = []
    for p in d["paths"]:
        if p["op"] in ("f", "f*", "B", "B*") and p["n_pts"] == 5 and p["fill"] and len(p["fill"]) == 3:
            x0, y0, x1, y1 = p["bbox"]
            if not (15 < x1 - x0 < 25 and 8 < y1 - y0 < 11):
                continue
            cand = [t for t in d["texts"] if 0 < t["x"] - x1 < x_text_gap and y0 - 2 < t["y"] < y1 + 6 and "Arial" in str(t["font"])]
            if not cand:
                continue
            t = max(cand, key=lambda t: t["y"])          # first line of a wrapped legend entry
            more = [u for u in d["texts"] if abs(u["x"] - t["x"]) < 0.5 and 0 < t["y"] - u["y"] < 10.5 and u["font"] == t["font"]]
            label = " ".join([t["s"].strip()] + [u["s"].strip() for u in sorted(more, key=lambda u: -u["y"])])
            out.append(dict(label=label, rgb=tuple(int(round(v * 255)) for v in p["fill"]), bbox=p["bbox"]))
    return out
