"""Figure style shared by the figure scripts: type, colours, map furniture. No data decisions are made here."""
import os
import re
import numpy as np
from matplotlib.font_manager import FontProperties
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, to_rgb

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600"]            # categorical slots 1-4, fixed order
BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
SEQ = LinearSegmentedColormap.from_list("seq_blue", ["#eaf3fe"] + BLUES)
LEVELS = ["#f0b4cf", "#d1437e", "#7a1040"]                     # level low, medium, high: kept apart from the blue 0-1 ramp
INFILL = "#00b894"                                           # infilled land: kept apart from the blue ramp of the reclamation periods
DETECT = "#00896b"                                           # detected / not detected
GREYS = LinearSegmentedColormap.from_list("seq_grey", ["#f3f3f3", "#3d3d3d"])   # 0-1 strength next to a diverging blue-orange map
EMPTY, ZONE_LINE = "#d4d4d4", "#8a8a8a"                      # cell without a value; zone boundary
ZONE_TINT = [tuple(np.array(to_rgb(c)) + (1 - np.array(to_rgb(c))) * 0.72) for c in CAT]   # zone fills, in ZONE_ORDER
DIV = LinearSegmentedColormap.from_list("div", ["#1757ac", "#6aabf1", "#efefef", "#f6a27a", "#b8481a"])
NEUTRAL, SITE_FILL = "#efefef", "#f6f6f6"
ZONE_ORDER = ["North", "Central", "Texaco", "Breach"]
ZONE_NAME = {"North": "North", "Central": "Central", "Texaco": "Texaco", "Breach": "Dagenham Breach"}
MM = 1 / 25.4

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 7.5,
    "axes.titlesize": 8, "axes.labelsize": 7.5, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "savefig.dpi": 300, "pdf.fonttype": 42, "svg.fonttype": "none", "figure.facecolor": "white", "axes.facecolor": "white",
})


def save(fig, figs_dir, name):
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(figs_dir, name + "." + ext), bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


NBSP = chr(160)


def _wrap(fig, renderer, s, width_px, fontsize, weight, cjk, balance=True):
    """Break s into lines no wider than width_px. Chinese text breaks between characters, English between words."""
    s = re.sub(" ([=<≥]) ", NBSP + r"\1" + NBSP, s)           # 'n = 121' and 'p < 0.05' stay on one line
    tokens = re.findall("二?苯并\\([a-z,]+\\)荧?[芘蒽]|[A-Za-z0-9×ρη²*][A-Za-z0-9.,%()×–−+/=<>≥ρη²'*" + NBSP + "-]*|.", s) if cjk else re.findall("[^ ]+ *", s)
    if cjk:
        width_px -= fontsize * fig.dpi / 72                    # a closing punctuation mark may hang one character past the break
    probe = fig.text(0, 0, s, fontsize=fontsize, fontweight=weight)
    total = probe.get_window_extent(renderer).width
    n = int(np.ceil(total / width_px))
    if balance and n > 1:                                      # lines of similar length instead of a short last line
        width_px = min(width_px, total / n * 1.12)
    lines, cur = [], ""
    for tok in tokens:
        probe.set_text((cur + tok).rstrip())
        if cur.strip() and probe.get_window_extent(renderer).width > width_px and tok not in "，。；：、）》”":
            cur = cur.rstrip()
            keep = len(cur.rstrip("（《“"))                      # an opening bracket goes to the next line with what follows it
            if cjk:                                            # a comma or full stop just before the break: break after it
                near = max(cur.rfind(c, max(0, keep - 4), keep - 1) for c in "，。；、")
                keep = near + 1 if near > 0 else keep
            lines.append(cur[:keep])
            cur = cur[keep:] + tok.lstrip()
        else:
            cur += tok
    probe.remove()
    lines.append(cur.rstrip())
    if not cjk and len(lines) > 1 and " " not in lines[-1] and lines[-2].count(" ") > 1:       # no single word alone on the last line
        head, word = lines[-2].rsplit(" ", 1)
        lines[-2:] = [head, word + " " + lines[-1]]
    return lines


def header(fig, title, finding, cjk=False):
    """Figure title and the one-sentence finding above the drawing, as wide as the drawing."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    bb = fig.get_tightbbox(r)                                  # inches
    W, H = fig.get_size_inches()
    x = bb.x0 + 0.6 * MM                                       # just inside the left edge of the drawing
    px = (bb.width - 1.2 * MM) * fig.dpi
    rows = [(s, 7.0, "normal") for s in _wrap(fig, r, finding, px, 7.0, "normal", cjk)[::-1]]
    rows += [(s, 8.5, "bold") for s in _wrap(fig, r, title, px, 8.5, "bold", cjk)[::-1]]
    y = bb.y1 + 3.0 * MM
    for n, (s, fs, w) in enumerate(rows):
        if n and w != rows[n - 1][2]:
            y += 0.9 * MM
        fig.text(x / W, y / H, s, ha="left", va="bottom", fontsize=fs, fontweight=w, color=INK)
        y += fs * 1.42 / 72


def notes(fig, x, y, width, paragraphs, cjk=False, size=6.0):
    """Short notes under or beside a drawing: each paragraph wrapped to `width`, from (x, y) downwards (figure fractions)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    H = fig.get_size_inches()[1]
    for p in paragraphs:
        for line in _wrap(fig, r, p, width * fig.bbox.width, size, "normal", cjk):
            fig.text(x, y, line, ha="left", va="top", fontsize=size, color=INK2)
            y -= size * 1.38 / 72 / H
        y -= size * 0.35 / 72 / H


def title_above_ticks(fig, ax, text, size=7.5):
    """Panel title above the column labels drawn at the top of ax."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    top = max([l.get_window_extent(r).y1 for l in ax.get_xticklabels() if l.get_text()] + [ax.get_window_extent(r).y1])
    ax.text(0.0, ax.transAxes.inverted().transform((0, top))[1], text, transform=ax.transAxes, ha="left", va="bottom", fontsize=size, color=INK)


def matrix(ax, M, cmap, vmin, vmax, star=None, outline=None, size=5.6):
    """A table of coloured cells with the value printed in each; * where `star` is true, a frame where `outline` is true."""
    im = ax.imshow(M.to_numpy(float), cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.iat[i, j]
            if v == v:
                dark = abs(v) > 0.62 if vmin < 0 else v > 0.55
                s = ("%.2f" % (v if abs(v) >= 0.005 else 0.0)).replace("-", "−") + ("*" if star is not None and star.iat[i, j] else "")
                ax.text(j, i, s, ha="center", va="center", fontsize=size, color="white" if dark else INK)
                if outline is not None and outline.iat[i, j]:
                    ax.add_patch(plt.Rectangle((j - 0.44, i - 0.44), 0.88, 0.88, fill=False, ec=INK, lw=0.7, zorder=3))
    ax.set_xticks(range(M.shape[1]))
    ax.set_yticks(range(M.shape[0]))
    ax.tick_params(length=0, pad=2)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-0.5, M.shape[1]), minor=True)
    ax.set_yticks(np.arange(-0.5, M.shape[0]), minor=True)
    ax.grid(which="minor", color="white", lw=1.0)
    ax.tick_params(which="minor", length=0)
    return im


def columns_on_top(ax, labels, size=6.3):
    """Column names above a matrix, slanted so that full names fit."""
    ax.xaxis.tick_top()
    ax.set_xticklabels(labels, rotation=40, ha="left", rotation_mode="anchor", fontsize=size)


class KeyRow:
    """Key blocks with a bold heading, placed left to right from (x, y) in figure fractions; each block is as wide as its text."""

    def __init__(self, fig, x, y, gap=0.028):
        self.fig, self.x, self.y, self.gap = fig, x, y, gap

    def _advance(self, *artists):
        self.fig.canvas.draw()
        r = self.fig.canvas.get_renderer()
        self.x = max(a.get_window_extent(r).x1 for a in artists) / self.fig.bbox.width + self.gap

    def block(self, heading, handles, labels, **kw):
        """heading None: no heading line; ' ': an empty heading line, so that the entries align with those of a headed block."""
        lg = self.fig.legend(handles, labels, title=heading, loc="upper left", bbox_to_anchor=(self.x, self.y), alignment="left", borderpad=0, borderaxespad=0,
                             title_fontproperties=FontProperties(weight="bold", size=6.5), handletextpad=0.4, labelspacing=0.45, **kw)
        self._advance(lg)

    def colourbar(self, heading, mappable, label, width=0.13):
        H = self.fig.get_size_inches()[1]
        head = self.fig.text(self.x, self.y, heading or "", ha="left", va="top", fontsize=6.5, fontweight="bold", color=INK)
        cax = self.fig.add_axes([self.x, self.y - (6.2 if heading else 2.6) * MM / H, width, 1.8 * MM / H])
        cb = self.fig.colorbar(mappable, cax=cax, orientation="horizontal", ticks=[0, 0.5, 1])
        cb.outline.set_visible(False)
        cb.ax.tick_params(length=2, labelsize=6)
        cax.set_xlabel(label, fontsize=6.5, color=INK, labelpad=2)
        self._advance(head, cax)


def zone_key():
    """Legend handle for the zone boundaries drawn on the maps."""
    return plt.Line2D([0], [0], color=ZONE_LINE, lw=0.7)


def panel_label(ax, letter, title=None, x=0.0, y=1.02, size=7.5):
    ax.text(x, y, "(%s)" % letter + ("  " + title if title else ""), transform=ax.transAxes, ha="left", va="bottom", fontsize=size, color=INK,
            fontweight="bold" if not title else "normal")


def panel_titles(ax, letter, title, sub, size=7.5):
    """Panel title with two grey lines under it (in `sub` the two lines are separated by |). The drawing starts below them."""
    ax.text(0.0, 1.105, "(%s)  %s" % (letter, title), transform=ax.transAxes, ha="left", va="bottom", fontsize=size, color=INK)
    ax.text(0.0, 1.095, sub.replace("|", "\n"), transform=ax.transAxes, ha="left", va="top", fontsize=5.6, color=INK2, linespacing=1.25)


def mark(marker="o", ms=3.2, **kw):
    """A point symbol for a key."""
    return plt.Line2D([0], [0], marker=marker, ls="", ms=ms, **kw)


class Grid:
    """The 5 m grid of folder 06 as arrays (row 0 = southernmost)."""

    def __init__(self, grid_csv):
        g = pd.read_csv(grid_csv)
        self.df = g
        self.e0, self.n0 = g.easting.min() - 2.5, g.northing.min() - 2.5
        self.ci = ((g.easting - self.e0) // 5).astype(int).to_numpy()
        self.ri = ((g.northing - self.n0) // 5).astype(int).to_numpy()
        self.shape = (self.ri.max() + 1, self.ci.max() + 1)
        self.extent = (self.e0, self.e0 + 5 * self.shape[1], self.n0, self.n0 + 5 * self.shape[0])
        self.mask = np.zeros(self.shape, bool)
        self.mask[self.ri, self.ci] = True
        self.zone = self.raster(g.zone.map({z: i for i, z in enumerate(ZONE_ORDER)}).to_numpy(float))
        self.index = pd.Series(np.arange(len(g)), index=g.cell_id)

    def raster(self, values):
        a = np.full(self.shape, np.nan)
        a[self.ri, self.ci] = values
        return a

    def edges(self, cat):
        """Line segments between neighbouring cells whose category differs (NaN counts as a category)."""
        c = np.where(np.isnan(cat), -1, cat)
        p = np.pad(c, 1, constant_values=-1)
        segs = []
        rr, cc = np.where(p[:, 1:] != p[:, :-1])           # vertical edges
        for r, k in zip(rr, cc):
            if 1 <= r <= c.shape[0]:
                x = self.e0 + 5 * k
                segs.append([(x, self.n0 + 5 * (r - 1)), (x, self.n0 + 5 * r)])
        rr, cc = np.where(p[1:, :] != p[:-1, :])           # horizontal edges
        for r, k in zip(rr, cc):
            if 1 <= k <= c.shape[1]:
                y = self.n0 + 5 * r
                segs.append([(self.e0 + 5 * (k - 1), y), (self.e0 + 5 * k, y)])
        return segs

    def base(self, ax, zones=True, fill=SITE_FILL):
        ax.imshow(np.where(self.mask, 1.0, np.nan), origin="lower", extent=self.extent, cmap=ListedColormap([fill]), interpolation="nearest", zorder=0)
        if zones:
            ax.add_collection(LineCollection(self.edges(self.zone), colors=ZONE_LINE, linewidths=0.45, zorder=3))
        ax.add_collection(LineCollection(self.edges(np.where(self.mask, 1.0, np.nan)), colors=INK, linewidths=0.6, zorder=4))
        ax.set_xlim(self.extent[0] - 15, self.extent[1] + 15)
        ax.set_ylim(self.extent[2] - 48, self.extent[3] + 15)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)

    def show(self, ax, values, cmap, vmin=None, vmax=None, **kw):
        return ax.imshow(self.raster(values), origin="lower", extent=self.extent, cmap=cmap, vmin=vmin, vmax=vmax, interpolation="nearest", zorder=1, **kw)

    def scalebar(self, ax, length=100, x=None, y=None):
        x = self.extent[0] + 5 if x is None else x
        y = self.extent[2] - 2 if y is None else y
        ax.plot([x, x + length], [y, y], color=INK, lw=1.2, solid_capstyle="butt", zorder=6, clip_on=False)
        for xx in (x, x + length):
            ax.plot([xx, xx], [y, y + 8], color=INK, lw=0.6, zorder=6, clip_on=False)
        ax.text(x + length / 2, y - 6, "%d m" % length, ha="center", va="top", fontsize=6, color=INK2)

    def north(self, ax, x=None, y=None):
        x = self.extent[1] - 20 if x is None else x
        y = self.extent[3] - 55 if y is None else y
        ax.annotate("", xy=(x, y + 45), xytext=(x, y), arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7, mutation_scale=7), zorder=6)
        ax.text(x, y + 48, "N", ha="center", va="bottom", fontsize=6.5, color=INK)

    def coords(self, ax, step=200):
        """British National Grid ticks on one panel."""
        ex = np.arange(np.ceil(self.extent[0] / step) * step, self.extent[1], step)
        ny = np.arange(np.ceil(self.extent[2] / step) * step, self.extent[3], step)
        ax.set_xticks(ex)
        ax.set_yticks(ny)
        ax.set_xticklabels(["%d" % v for v in ex])
        ax.set_yticklabels(["%d" % v for v in ny], rotation=90, va="center")
        ax.tick_params(length=2, pad=1.5, labelsize=5.5)
        for s in ("bottom", "left"):
            ax.spines[s].set_visible(True)
