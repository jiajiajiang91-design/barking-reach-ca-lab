"""Shared by the four figure scripts fig09–fig12: the tables they read, the names and colours of the methods, small drawing helpers.

Text on the figures: scripts/figtext_train.py (English, Chinese), fetched with t(key). Names shared with figures 1-8 (indicators, zones)
come from the text table of folder 09. Arguments zh and bare work as in folder 09 (scripts/figlang.py there)."""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import D_LAYERS, D_GRID, DATA, CHECKS, FIGS, CFG, CONT, BIN, NC, SCORE_ROWS, nca_weight_count
sys.path.insert(0, os.path.join(D_LAYERS, "scripts"))
from figtext import TEXT
from figtext_train import TEXT_TRAIN
assert not set(TEXT) & set(TEXT_TRAIN)
TEXT.update(TEXT_TRAIN)
from figstyle import _wrap, plt, Grid, zone_key, mark, INK, INK2, GRID, AXIS, CAT, BLUES, SEQ, DIV, MM, SITE_FILL, ZONE_TINT, INFILL
from figlang import t, finish, note, LANG
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch

W = 174.0
ZH = LANG == "zh"
G = Grid(os.path.join(D_GRID, "data", "grid_cells.csv"))
M = pd.read_csv(os.path.join(DATA, "model_inputs.csv"))                 # one row per cell: input channels, soil, sampled
CH = pd.read_csv(os.path.join(DATA, "input_channels.csv"))
T = pd.read_csv(os.path.join(DATA, "targets.csv"))                      # one row per sampled location
SP = pd.read_csv(os.path.join(DATA, "splits.csv"))
SC = pd.read_csv(os.path.join(CHECKS, "04_scores_by_split.csv"))
SUMMARY = pd.read_csv(os.path.join(CHECKS, "04_scores_summary.csv"))
SKILL = SUMMARY[SUMMARY.scheme == "random"].pivot(index="method", columns="outcome", values="skill_mean")      # mean of the 15 random folds
assert (M.cell_id.to_numpy() == G.df.cell_id.to_numpy()).all()
Y = np.column_stack([np.log10(T[c]) for c in CONT] + [T[b] for b in BIN])                                        # measured, per sampled location
SOIL = M.soil.to_numpy() == 1
LAYERS = list(dict.fromkeys(CH[CH.included == 1].layer))
FITS = pd.read_csv(os.path.join(DATA, "cv_fits.csv"))
PAIRS = pd.read_csv(os.path.join(CHECKS, "04_pairs.csv"))
RANK = pd.read_csv(os.path.join(CHECKS, "04_rank_agreement.csv"))
RANK = RANK[RANK.scheme == "random"].groupby(["outcome", "method"]).value.mean().unstack()                        # mean of the 15 random folds
CATALOGUE = pd.read_csv(os.path.join(D_LAYERS, "data", "layer_catalogue.csv")).set_index("layer")

METHODS = ["zone", "rule_ca", "rf", "nca"]
COL = {"zone": CAT[3], "rule_ca": CAT[1], "rf": CAT[2], "nca": CAT[0]}    # one colour per method in figures 9-17
MARK = {"zone": "s", "rule_ca": "D", "rf": "^", "nca": "o"}
STRUCT = "#9a9a9a"
MAP_RATIO = (G.extent[3] - G.extent[2] + 24) / (G.extent[1] - G.extent[0] + 24)
AS_RANGE = (np.log10(8), np.log10(400))
AS_TICKS = ([np.log10(v) for v in (10, 30, 100, 300)], ["10", "30", "100", "300"])


def layer_name(layer):
    return CATALOGUE.label_cn[layer] if ZH else CATALOGUE.label[layer].replace("2-4", "2–4")


def signed(x):
    return ("%+.2f" % x).replace("-", "−")


def new(height):
    return plt.figure(figsize=(W * MM, height * MM))


def axmm(fig, x, y, w, h):
    """Axes placed in mm from the top-left corner of the figure."""
    H = fig.get_figheight() / MM
    return fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H])


def textmm(fig, x, y, s, size=6.0, color=INK, **kw):
    """Text placed in mm from the top-left corner of the figure."""
    kw.setdefault("va", "top")
    kw.setdefault("linespacing", 1.28)
    return fig.text(x / W, 1 - y / (fig.get_figheight() / MM), s, fontsize=size, color=color, **kw)


def wrapped(fig, s, width, size, weight="normal", balance=True):
    """s broken into lines no wider than `width` mm; a line break in s starts a new paragraph."""
    r = fig.canvas.get_renderer()
    return "\n".join(line for part in s.split("\n") for line in _wrap(fig, r, part, (width if ZH else 0.985 * width) * MM * fig.dpi, size, weight, ZH, balance))


def lines_mm(text, size, spacing=1.22):
    """Height in mm of a block of text."""
    return (text.count("\n") + 1) * size * spacing / 72 * 25.4


def panel(fig, x, y, letter, title, sub=None, size=7.5):
    """Panel letter and title at (x, y) mm; `sub` is a second, grey line that states what the panel shows or finds."""
    textmm(fig, x, y, "(%s)  %s" % (letter, title), size=size, va="center")
    if sub:
        textmm(fig, x + 5.3, y + 2.1, sub, size=6.0, color=INK2)


def heading(fig, x, y, letter, title, width, sub=None, size=7.5):
    """Panel letter and title from (x, y) mm downwards, wrapped to `width` mm; `sub`: grey lines below it. Returns the y below the block."""
    s = wrapped(fig, "(%s)  %s" % (letter, title), width, size)
    textmm(fig, x, y, s, size=size, linespacing=1.2)
    y += lines_mm(s, size, 1.2) + 0.7
    if sub:
        s = wrapped(fig, sub, width, 5.8)
        textmm(fig, x, y, s, size=5.8, color=INK2, linespacing=1.25)
        y += lines_mm(s, 5.8, 1.25) + 0.7
    return y


def para(fig, x, y, s, width, size=5.6, color=INK2):
    """Wrapped grey note from (x, y) mm downwards. Returns the y below it."""
    s = wrapped(fig, s, width, size)
    textmm(fig, x, y, s, size=size, color=color, linespacing=1.28)
    return y + lines_mm(s, size, 1.28) + 1.0


def method_head(ax, m, size=6.4):
    """Name of a method above a map, with a bar in its colour."""
    ax.text(0.5, 1.03, t("m." + m), transform=ax.transAxes, ha="center", va="bottom", fontsize=size, color=INK, fontweight="bold")
    ax.add_line(plt.Line2D([0.06, 0.94], [1.012, 1.012], transform=ax.transAxes, color=COL[m], lw=1.8, solid_capstyle="butt", clip_on=False))


def ind(k):
    """Name of an outcome as in figures 1-8."""
    return t("ind." + k)


def site_map(ax, values, cmap, vmin, vmax, zones=True):
    """Values on the soil cells; cells that are a structure in grey."""
    G.base(ax, zones=zones)
    im = G.show(ax, np.where(SOIL, values, np.nan), cmap, vmin, vmax)
    G.show(ax, np.where(SOIL, np.nan, 1.0), ListedColormap([STRUCT]))
    ax.set_ylim(G.extent[2] - 12, G.extent[3] + 12)
    ax.set_xlim(G.extent[0] - 12, G.extent[1] + 12)
    return im


def cbar(fig, im, x, y, w, label, ticks=None, ticklabels=None):
    cax = axmm(fig, x, y, w, 1.6)
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=1.5, labelsize=5.5, pad=1)
    if ticks is not None:
        cb.set_ticks(ticks)
        cb.set_ticklabels(ticklabels)
    cb.set_label(label, fontsize=6, labelpad=1.5)
    return cb


def stripes(ax, n):
    for i in range(0, n, 2):
        ax.axhspan(n - 1 - i - 0.5, n - 1 - i + 0.5, color="#f5f5f5", lw=0)


def rows_axis(ax, labels, size=6.2):
    """Categories on the y axis, first label on top, no axis line."""
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels[::-1], fontsize=size)
    ax.set_ylim(-0.6, len(labels) - 0.4)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
