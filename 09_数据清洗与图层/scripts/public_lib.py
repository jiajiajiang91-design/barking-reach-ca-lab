"""public_lib  Shared helpers for the 22* scripts (public / licensed geodata layers on the 5 m grid).

Not run on its own. Loaded by path from 31–36 (the interpreter runs with -I, so the script folder is not on
sys.path). Reads inputs only; writes only under 09_数据清洗与图层/{data,checks}.
"""
import hashlib
import os
import struct
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # 09_数据清洗与图层
BASE = os.path.dirname(ROOT)                      # 10_261116_CDRF2027投稿准备
DATA = os.path.join(ROOT, "data")
CHECKS = os.path.join(ROOT, "checks")
for _p in (DATA, CHECKS):
    os.makedirs(_p, exist_ok=True)

GRID_CSV = os.path.join(BASE, "06_网格与起始状态", "data", "grid_cells.csv")
HOLES_CSV = os.path.join(BASE, "03_孔位定位核实", "data", "holes_master.csv")
D_PUBLIC = os.path.join(BASE, "01_资料/公开数据")
LANDFILL = os.path.join(D_PUBLIC, "ea_historic_landfill_bbox1km.geojson")
LIDAR = os.path.join(D_PUBLIC, "ea_lidar_composite_dtm_1m_site_bbox_wcs.tif")
BGS_HOLES = os.path.join(BASE, "04_BGS钻孔核对", "data", "bgs_holes.csv")
# 07_毕业设计 is three levels above BASE: BASE -> 论文-NCA -> 02_论文写作 -> 07_毕业设计
DIGIMAP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(BASE))), "06_前期场地分析", "GIS数据",
                       "Download_Barking+Reach+OS_2985207")
GPKG = os.path.join(DIGIMAP, "landline-historic_6402560", "landline-historic_6402560.gpkg")
CELL = 5.0


class Log:
    """Print and write the same lines to checks/<name>. No timestamps, so a re-run gives an identical file."""

    def __init__(self, name):
        self.f = open(os.path.join(CHECKS, name), "w", encoding="utf-8", newline="\n")
        self("python", sys.version.split()[0], "| numpy", np.__version__, "| pandas", pd.__version__)

    def __call__(self, *a):
        s = " ".join(str(x) for x in a)
        print(s)
        self.f.write(s + "\n")
        self.f.flush()

    def input(self, path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        self("INPUT", rel(path), "|", os.path.getsize(path), "bytes | sha256", h.hexdigest())

    def output(self, path, note=""):
        self("OUTPUT", rel(path), "|", os.path.getsize(path), "bytes", ("| " + note) if note else "")


def rel(path):
    """Path relative to BASE when inside it, else relative to the 07_毕业设计 folder."""
    p = os.path.abspath(path)
    try:
        r = os.path.relpath(p, BASE)
        if not r.startswith(".."):
            return r.replace("\\", "/")
        return os.path.relpath(p, os.path.dirname(os.path.dirname(os.path.dirname(BASE)))).replace("\\", "/")
    except ValueError:
        return p


# ---------------------------------------------------------------- grid
def load_grid():
    """Grid cells; checks that easting/northing are a regular 5 m lattice of row/col and returns the cell-edge origin."""
    g = pd.read_csv(GRID_CSV)
    e0 = (g.easting - CELL * g.col).unique()
    n0 = (g.northing - CELL * g.row).unique()
    assert len(e0) == 1 and len(n0) == 1, "grid is not a regular lattice of row/col"
    assert g.cell_id.is_unique
    origin = (float(e0[0]) - CELL / 2, float(n0[0]) - CELL / 2)   # outer corner of (row 0, col 0)
    return g, origin


def cell_lookup(g, origin):
    """Function (E, N) -> cell_id or '' ; a point on a shared edge goes to the cell to its east / north."""
    idx = {(int(r), int(c)): cid for r, c, cid in zip(g.row, g.col, g.cell_id)}

    def f(e, n):
        c = int(np.floor((e - origin[0]) / CELL))
        r = int(np.floor((n - origin[1]) / CELL))
        return idx.get((r, c), "")
    return f


def grid_bbox(g):
    """Outer edges of the grid cells: (E min, N min, E max, N max)."""
    return (g.easting.min() - CELL / 2, g.northing.min() - CELL / 2,
            g.easting.max() + CELL / 2, g.northing.max() + CELL / 2)


def load_holes():
    return pd.read_csv(HOLES_CSV)[["phase", "hole_id", "easting", "northing"]]


# ---------------------------------------------------------------- geometry
def points_in_rings(x, y, rings):
    """Even-odd rule over all rings (outer + holes). x, y: arrays; rings: list of (n,2) closed coordinate arrays."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    inside = np.zeros(x.shape, bool)
    for ring in rings:
        r = np.asarray(ring, float)
        for (x1, y1), (x2, y2) in zip(r[:-1, :2], r[1:, :2]):
            if y1 == y2:
                continue
            cross = (y1 > y) != (y2 > y)
            xint = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            inside ^= cross & (x < xint)
    return inside


def dist_to_segments(x, y, lines):
    """Minimum distance from each point to any segment of any polyline in `lines` (list of (n,2) arrays)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    d2 = np.full(x.shape, np.inf)
    for ln in lines:
        a = np.asarray(ln, float)
        for (ax, ay), (bx, by) in zip(a[:-1, :2], a[1:, :2]):
            dx, dy = bx - ax, by - ay
            l2 = dx * dx + dy * dy
            if l2 == 0:
                t = np.zeros(x.shape)
            else:
                t = np.clip(((x - ax) * dx + (y - ay) * dy) / l2, 0.0, 1.0)
            d2 = np.minimum(d2, (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2)
    return np.sqrt(d2)


def ring_area(ring):
    r = np.asarray(ring, float)
    return 0.5 * abs(float(np.sum(r[:-1, 0] * r[1:, 1] - r[1:, 0] * r[:-1, 1])))


# ---------------------------------------------------------------- GeoPackage binary geometry
def gpkg_geom(blob):
    """Decode a GeoPackage geometry blob (header + WKB). Returns (srs_id, wkb_type, coords).

    Header: 'GP', version, flags, srs_id (int32), optional envelope. Flags bit 0 = byte order of the header,
    bits 1-3 = envelope code (0 none, 1 xy = 32 bytes, 2/3 = 48 bytes, 4 = 64 bytes).
    Only the WKB types found in this file are handled: 1 Point, 2 LineString (2D).
    """
    assert blob[:2] == b"GP", "not a GeoPackage geometry blob"
    flags = blob[3]
    bo = "<" if flags & 1 else ">"
    srs = struct.unpack(bo + "i", blob[4:8])[0]
    env = (flags >> 1) & 7
    off = 8 + {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[env]
    w = blob[off:]
    wbo = "<" if w[0] == 1 else ">"
    t = struct.unpack(wbo + "I", w[1:5])[0]
    if t == 1:
        assert len(w) == 21
        return srs, t, np.array([struct.unpack(wbo + "dd", w[5:21])])
    if t == 2:
        n = struct.unpack(wbo + "I", w[5:9])[0]
        assert len(w) == 9 + 16 * n
        return srs, t, np.array(struct.unpack(wbo + "d" * (2 * n), w[9:9 + 16 * n])).reshape(n, 2)
    raise ValueError(f"unhandled WKB type {t}")


# ---------------------------------------------------------------- quick-look plot
def quicklook(g, origin, values, title, fname, kind="continuous", overlay=None, cbar_label="", classes=None):
    """Plain verification plot of one layer on the grid, with the hole positions of holes_master.csv.

    kind 'continuous': values are floats (NaN = blank, drawn grey).  kind 'class': values are strings, `classes`
    is the ordered list of class names.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    nr, nc = int(g.row.max()) + 1, int(g.col.max()) + 1
    ext = (origin[0], origin[0] + nc * CELL, origin[1], origin[1] + nr * CELL)
    fig, ax = plt.subplots(figsize=(7.5, 10))
    present = np.zeros((nr, nc), bool)
    present[g.row.values, g.col.values] = True
    if kind == "continuous":
        a = np.full((nr, nc), np.nan)
        a[g.row.values, g.col.values] = np.asarray(values, float)
        blank = present & np.isnan(a)
        im = ax.imshow(a, origin="lower", extent=ext, cmap="viridis", interpolation="nearest")
        fig.colorbar(im, ax=ax, shrink=0.6, label=cbar_label)
        if blank.any():
            b = np.where(blank, 1.0, np.nan)
            ax.imshow(b, origin="lower", extent=ext, cmap=ListedColormap(["#bbbbbb"]), interpolation="nearest")
            ax.legend(handles=[Patch(color="#bbbbbb", label=f"no value ({int(blank.sum())} cells)")], loc="lower left",
                      fontsize=8)
    else:
        cols = ["#d9d9d9", "#d95f02", "#1b9e77", "#7570b3"][:len(classes)]
        a = np.full((nr, nc), np.nan)
        code = pd.Series(values).map({c: i for i, c in enumerate(classes)}).values
        a[g.row.values, g.col.values] = code
        ax.imshow(a, origin="lower", extent=ext, cmap=ListedColormap(cols), vmin=-0.5, vmax=len(classes) - 0.5,
                  interpolation="nearest")
        n = pd.Series(values).value_counts()
        ax.legend(handles=[Patch(color=cols[i], label=f"{c} ({int(n.get(c, 0))} cells)") for i, c in enumerate(classes)],
                  loc="lower left", fontsize=8)
    h = load_holes()
    ax.plot(h.easting, h.northing, "o", ms=2.5, mfc="white", mec="black", mew=0.6, ls="none")
    if overlay is not None:
        overlay(ax)
    ax.set_xlim(ext[0] - 10, ext[1] + 10)
    ax.set_ylim(ext[2] - 10, ext[3] + 10)
    ax.set_aspect("equal")
    ax.ticklabel_format(useOffset=False, style="plain")
    ax.tick_params(labelsize=7)
    ax.set_xlabel("Easting (m, EPSG:27700)")
    ax.set_ylabel("Northing (m, EPSG:27700)")
    ax.set_title(title + "\n(white dots: holes_master.csv, n=%d)" % len(h), fontsize=9)
    fig.tight_layout()
    out = os.path.join(CHECKS, fname)
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out
