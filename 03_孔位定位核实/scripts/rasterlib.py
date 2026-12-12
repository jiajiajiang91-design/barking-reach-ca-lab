"""Shared helpers for the raster steps (anaconda interpreter: numpy, PIL)."""
import os, json
import numpy as np
from PIL import Image
import pandas as pd
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MOS = os.path.join(ROOT, "work", "mosaic")
PUB = os.path.join(os.path.dirname(ROOT), "01_资料/公开数据")

def load_mosaic(name):
    im = np.asarray(Image.open(os.path.join(MOS, name + ".png")).convert("RGB")).astype(np.int16)
    meta = json.load(open(os.path.join(MOS, name + ".json")))
    return im, meta

def px_to_pt(meta, col, row):
    """Continuous pixel coordinates (col,row; pixel centre = integer + 0.5, origin top-left of the mosaic)
    -> page points (origin bottom-left). Exact per-strip mapping from the PDF placement matrices."""
    col = np.atleast_1d(np.asarray(col, float)); row = np.atleast_1d(np.asarray(row, float))
    x = meta["x0_pt"] + col * meta["width_pt"] / meta["width_px"]
    y = np.empty_like(row)
    for i, r in enumerate(row):
        s = meta["strips"][-1]
        for st in meta["strips"]:
            if r < st["row0"] + st["rows"]:
                s = st; break
        y[i] = s["top_pt"] - (r - s["row0"]) * s["height_pt"] / s["rows"]
    return x, y

def fit_affine(src, dst):
    """Least squares 6-parameter affine dst = [x y 1] @ P.  Returns P (3x2) and residual vectors."""
    src = np.asarray(src, float); dst = np.asarray(dst, float)
    A = np.c_[src, np.ones(len(src))]
    P, *_ = np.linalg.lstsq(A, dst, rcond=None)
    return P, A @ P - dst

def fit_similarity(src, dst, allow_rotation=True):
    """dst = s*R*src + t (4 parameters), or scale+translation only (3 parameters, no rotation)."""
    src = np.asarray(src, float); dst = np.asarray(dst, float)
    mx, my = src.mean(0), dst.mean(0)
    X, Y = src - mx, dst - my
    if allow_rotation:
        a = (X * Y).sum() / (X ** 2).sum()
        b = (X[:, 0] * Y[:, 1] - X[:, 1] * Y[:, 0]).sum() / (X ** 2).sum()
    else:
        a = (X * Y).sum() / (X ** 2).sum(); b = 0.0
    M = np.array([[a, b], [-b, a]])      # row-vector convention: dst = src @ M + t
    t = my - mx @ M
    P = np.vstack([M, t])
    return P, np.c_[src, np.ones(len(src))] @ P - dst

def fit_translation(src, dst, scale):
    """dst = scale*src + t with the scale fixed (e.g. from the stated drawing scale)."""
    src = np.asarray(src, float); dst = np.asarray(dst, float)
    t = (dst - scale * src).mean(0)
    P = np.vstack([np.eye(2) * scale, t])
    return P, np.c_[src, np.ones(len(src))] @ P - dst

def apply_affine(P, pts):
    pts = np.asarray(pts, float)
    return np.c_[pts, np.ones(len(pts))] @ P

def rmse(res):
    res = np.asarray(res, float)
    return float(np.sqrt((res ** 2).sum(1).mean())) if len(res) else float("nan")

def read_tif_simple(path):
    """Read a single-band GeoTIFF with PIL; returns array, x0 (west edge), y0 (north edge), pixel size, nodata."""
    im = Image.open(path)
    arr = np.asarray(im).astype(float)
    tags = im.tag_v2
    scale = tags.get(33550); tie = tags.get(33922)
    nod = tags.get(42113)
    try:
        nod = float(str(nod).strip("\x00 ")) if nod is not None else None
    except ValueError:
        nod = None
    return arr, tie[3], tie[4], scale[0], scale[1], nod

def pt_to_px(meta, x, y):
    """Inverse of px_to_pt (page points -> continuous mosaic pixel coordinates)."""
    x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float))
    col = (x - meta["x0_pt"]) * meta["width_px"] / meta["width_pt"]
    row = np.empty_like(y)
    for i, v in enumerate(y):
        s = meta["strips"][-1]
        for k, st in enumerate(meta["strips"]):
            nxt = meta["strips"][k + 1]["top_pt"] if k + 1 < len(meta["strips"]) else -1e9
            if v > nxt:
                s = st; break
        row[i] = s["row0"] + (s["top_pt"] - v) * s["rows"] / s["height_pt"]
    return col, row

def invert_affine(P):
    M = P[:2]; t = P[2]
    Mi = np.linalg.inv(M)
    return np.vstack([Mi, -t @ Mi])


# ---- symbol detection in the 150 dpi ArcMap map-frame rasters (Drawing 4, Site zones, groundwater drawings)
LEG = {"BH_40m_Chalk": (209, 255, 115), "BH_30m_ThanetSand": (0, 92, 230), "BH_20m_LambethGroup": (133, 77, 0),
       "BH_15m_RiverTerraceDeposits": (255, 170, 0), "BH_Alluvium": (38, 115, 0), "BH_MadeGround": (168, 0, 0),
       "Trial trench": (132, 0, 168)}       # legend fill colours of the drawing (content stream values x 255)
S8 = np.ones((3, 3), bool)

def detect_symbols(name):
    im, meta = load_mosaic(name)
    im = im.astype(np.float64)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    out = []
    # --- colour symbols: pixels within 60 RGB units of a legend colour
    for cls, c in LEG.items():
        dist = np.sqrt((r - c[0]) ** 2 + (g - c[1]) ** 2 + (b - c[2]) ** 2)
        lab, n = ndi.label(dist < 60, structure=S8)
        for i, sl in enumerate(ndi.find_objects(lab), 1):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            m = lab[sl] == i
            area = int(m.sum())
            if not (8 <= w <= 30 and 8 <= h <= 30 and area >= 30):
                continue
            rr, cc = np.nonzero(m)
            out.append(dict(cls=cls, col=sl[1].start + cc.mean() + 0.5, row=sl[0].start + rr.mean() + 0.5, area=area, w=w, h=h))
    # --- trial pits: dark pixels, opened with a 3x3 element to remove label strokes
    dark = (r < 90) & (g < 90) & (b < 90)
    op = ndi.binary_opening(dark, structure=S8)
    lab, n = ndi.label(op, structure=S8)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        m = lab[sl] == i
        area = int(m.sum())
        if not (10 <= w <= 20 and 10 <= h <= 20 and 60 <= area <= 200):
            continue
        rr, cc = np.nonzero(m)
        out.append(dict(cls="Trial pit", col=sl[1].start + cc.mean() + 0.5, row=sl[0].start + rr.mean() + 0.5, area=area, w=w, h=h))
    D = pd.DataFrame(out)
    D["x_pt"], D["y_pt"] = px_to_pt(meta, D.col.to_numpy(), D.row.to_numpy())
    return D, meta

