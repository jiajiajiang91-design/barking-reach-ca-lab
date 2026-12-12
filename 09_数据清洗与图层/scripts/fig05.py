"""Figures 5a and 5b: the per-cell layers of recorded disturbance, ground surface and coverage, with the type of each variable.

fig 5a  layers read from documents (drawings of 1992 and 2021): binary, categorical and ordinal variables
fig 5b  layers from public datasets, earlier logs and the coverage of the 2020-22 investigation: continuous variables
Under each panel title: the type of the variable and its values. Continuous layers are drawn with their 0-1 value from
data/layers_cells_encoded.csv, so the colour scale is the same in every panel. Cells the source does not cover are grey.

Input : 06_网格与起始状态/data/grid_cells.csv, data/layers_cells.csv, data/layers_cells_encoded.csv, data/layer_catalogue.csv, data/holes_clean.csv, data/phase2_holes_clean.csv
Output: figures/fig05a_layers_documents, fig05b_layers_public (.png 300 dpi and .pdf)
The figures only draw values already in those files; the counts in the titles and findings are computed here. No interpolation. No random numbers.
Text: figtext.py. Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig05.py [zh] [bare]
"""
import os
import sys
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib import patheffects as pe
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, FIGS, D_GRID
from figstyle import plt, panel_titles, mark, Grid, KeyRow, zone_key, INK, CAT, SEQ, BLUES, INFILL, MM, SITE_FILL, EMPTY
from figlang import t, finish

G = Grid(os.path.join(D_GRID, "data", "grid_cells.csv"))
RAW = pd.read_csv(os.path.join(DATA, "layers_cells.csv"))
N01 = pd.read_csv(os.path.join(DATA, "layers_cells_encoded.csv"))
CATL = pd.read_csv(os.path.join(DATA, "layer_catalogue.csv")).set_index("layer")
HOLES = pd.concat([pd.read_csv(os.path.join(DATA, "holes_clean.csv")), pd.read_csv(os.path.join(DATA, "phase2_holes_clean.csv"))], ignore_index=True)
assert (RAW.cell_id == G.df.cell_id).all() and (N01.cell_id == G.df.cell_id).all()
STRUCT = "#6e6e6e"
EDGE = "#c2c2c2"


def below(ax, handles, labels, x=-0.02):
    """Key of one panel, under the panel."""
    ax.legend(handles, labels, loc="upper left", bbox_to_anchor=(x, 0.0), handlelength=0.9, handleheight=0.7, handletextpad=0.4, labelspacing=0.25, fontsize=5.6,
              borderaxespad=0)


def grey_where_unknown(ax, known):
    if (~known).any():
        G.show(ax, np.where(known, np.nan, 1.0), ListedColormap([EMPTY]))


def paint(ax, yes, colour):
    G.show(ax, np.where(yes, 1.0, np.nan), ListedColormap([colour]))


def binary(ax, layers, colours):
    """One or several yes-no layers in one panel; later layers are drawn on top."""
    G.base(ax)
    grey_where_unknown(ax, RAW[layers].notna().all(axis=1).to_numpy())
    for k, c in zip(layers, colours):
        paint(ax, RAW[k].to_numpy() == 1, c)
    return [Patch(fc=c) for c in colours]


def classes(ax, layer, values, colours):
    """A layer of classes, one colour per class. Returns the key handles."""
    G.base(ax)
    grey_where_unknown(ax, RAW[layer].notna().to_numpy())
    G.show(ax, RAW[layer].map({v: i for i, v in enumerate(values)}).to_numpy(float), ListedColormap(colours), -0.5, len(values) - 0.5)
    return [Patch(fc=c, ec=EDGE if c == SITE_FILL else "none", lw=0.4) for c in colours]


def ramp(n, start=0.12):
    return [SEQ(x) for x in np.linspace(start, 1.0, n)]


def rng(layer, fmt):
    q = CATL.loc[layer]
    return fmt % q.scale_min, fmt % q.scale_max


def continuous(ax, layer, letter, unit, fmt="%.0f"):
    G.base(ax)
    v = N01[layer + "_n"].to_numpy(float)
    grey_where_unknown(ax, ~np.isnan(v))
    im = G.show(ax, v, SEQ, 0, 1)
    panel_titles(ax, letter, t("fig05b." + letter), t("fig05b.sub.log" if "log" in CATL.loc[layer, "encoding"] else "fig05b.sub", *rng(layer, fmt), unit), size=7)
    return im


def frame(fig, axes, top, bottom):
    fig.subplots_adjust(wspace=0.05, top=top, bottom=bottom, left=0.02, right=0.98)
    G.scalebar(axes[1], x=G.extent[0] + 10, y=G.extent[2] - 22)
    G.north(axes[1])


# ---- fig 5a: layers read from documents ----
PERIODS = ["1st RECLAIMED 1721-1862", "1st RECLAIMED 1897-1920", "1st RECLAIMED 1920-1940", "1st RECLAIMED POST 1940"]
LANDUSE = sorted(c for c in RAW.d6_landuse.dropna().unique() if c != "none")
RAIL = ["d6_rail_1916", "d6_rail_1939", "d6_rail_1966"]
DEPTHS = [0.0, 0.5, 1.0, 3.0, 5.0, 14.0]
PLANT = ["d5_station_structure", "d5_fuel_oil", "d5_chemical", "d5_electrical", "d5_water_tank"]
assert set(RAW.bb_fill_age.dropna()) == set(PERIODS) and set(RAW.d4_excav_depth_m.dropna()) == set(DEPTHS)

fig, axes = plt.subplots(1, 6, figsize=(174 * MM, 104 * MM))
ax = axes[0]
h = classes(ax, "bb_fill_age", PERIODS, ramp(len(PERIODS)))
paint(ax, RAW.bb_excav_2_4m.to_numpy() == 1, INK)
panel_titles(ax, "a", t("fig05a.a"), t("fig05a.a.sub", len(PERIODS)), size=7)
below(ax, h + [Patch(fc=INK), Patch(fc=EMPTY)], ["1721–1862", "1897–1920", "1920–1940", t("fig05a.after1940"), t("fig05a.excav"), t("fig05a.unclassified")])

ax = axes[1]
binary(ax, ["d6_infilled"], [INFILL])
infilled = RAW.d6_infilled.to_numpy() == 1
panel_titles(ax, "b", t("fig05a.b"), t("fig05a.b.sub", "{:,}".format(int(infilled.sum()))), size=7)

ax = axes[2]
h = classes(ax, "d6_landuse", LANDUSE, ramp(len(LANDUSE)))
for i, c in enumerate(LANDUSE):                               # number each class on its largest patch
    lab, n = ndimage.label(G.raster((RAW.d6_landuse == c).to_numpy(float)) == 1)
    rr, cc = np.where(lab == 1 + int(np.argmax(ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1)))))
    k = int(np.argmin((rr - rr.mean()) ** 2 + (cc - cc.mean()) ** 2))
    ax.text(G.extent[0] + 5 * cc[k] + 2.5, G.extent[2] + 5 * rr[k] + 2.5, str(i + 1), ha="center", va="center", fontsize=5.2, color=INK, zorder=7,
            path_effects=[pe.withStroke(linewidth=1.3, foreground="white")])
panel_titles(ax, "c", t("fig05a.c"), t("fig05a.c.sub", len(LANDUSE), len(LANDUSE)), size=7)
below(ax, h, ["%d  %s" % (i + 1, t("fig05a.lu." + c)) for i, c in enumerate(LANDUSE)])

ax = axes[3]
h = binary(ax, RAIL, CAT[:3])
panel_titles(ax, "d", t("fig05a.d"), t("fig05a.d.sub", len(RAIL)), size=7)
below(ax, h, [k[-4:] for k in RAIL], x=0.22)                  # clear of the key of (c)

ax = axes[4]
h = classes(ax, "d4_excav_depth_m", DEPTHS, [SITE_FILL] + ramp(len(DEPTHS) - 1, 0.2))
panel_titles(ax, "e", t("fig05a.e"), t("fig05a.e.sub", len(DEPTHS)), size=7)
below(ax, h, [t("fig05a.depth0")] + ["%g m" % d for d in DEPTHS[1:]])

ax = axes[5]
h = binary(ax, PLANT, [STRUCT] + CAT)
panel_titles(ax, "f", t("fig05a.f"), t("fig05a.f.sub", len(PLANT)), size=7)
below(ax, h, [t("fig05a." + k) for k in ("structures", "fuel", "chemical", "electrical", "water")])

frame(fig, axes, top=0.86, bottom=0.27)
KeyRow(fig, 0.02, 0.045).block(None, [Patch(fc=SITE_FILL, ec=EDGE, lw=0.4), zone_key()], [t("fig05a.nothing"), t("map.zone_line")], ncol=2, columnspacing=1.6,
                               handlelength=1.0, handleheight=0.8)
n_binary = 1 + 1 + len(RAIL) + len(PLANT)                     # excavation 2-4 m, infilled land, railway lines, station plant
finish(fig, FIGS, "fig05a_layers_documents", (), (2 + 1 + n_binary, 2, 1, n_binary, round(100 * infilled.mean()),
                                                round(100 * (G.df.zone[infilled] == "Breach").mean())))

# ---- fig 5b: public datasets, earlier logs, coverage ----
fig, axes = plt.subplots(1, 6, figsize=(174 * MM, 88 * MM))
im = continuous(axes[0], "ll2005_dist_tank_label_m", "a", "m")
paint(axes[0], RAW.ll2005_in_tank_ring.to_numpy() == 1, CAT[1])
below(axes[0], [Patch(fc=CAT[1])], [t("fig05b.tank")])
continuous(axes[1], "ea_hld_dagenham_dock_dist_m", "b", "m")
continuous(axes[2], "lidar_dtm_mean_mOD", "c", "m OD", "%.1f")
continuous(axes[3], "lidar_dtm_range_m", "d", "m", "%.3g")

ax = axes[4]                                                  # recorded at points only
G.base(ax)
m = RAW.bgs_mg_thickness_m.notna().to_numpy()
v = N01.loc[m, "bgs_mg_thickness_m_n"].to_numpy(float)
ax.scatter(RAW.easting[m], RAW.northing[m], s=9 + 14 * v, c=v, cmap=SEQ, vmin=0, vmax=1, edgecolor="white", linewidth=0.3, zorder=6)
panel_titles(ax, "e", t("fig05b.e"), t("fig05b.sub.cells", int(m.sum()), *rng("bgs_mg_thickness_m", "%.1f"), "m"), size=7)
below(ax, [mark(ms=3.4, mfc=BLUES[3], mec="white")], [t("fig05b.record")])

continuous(axes[5], "dist_mg_hole_m", "f", "m")
axes[5].scatter(HOLES.easting, HOLES.northing, s=1.6, color=INK, linewidth=0, zorder=5)
below(axes[5], [mark(ms=2.2, mfc=INK, mec="none")], [t("fig05b.hole")])

frame(fig, axes, top=0.84, bottom=0.22)
keys = KeyRow(fig, 0.03, 0.085)
keys.colourbar(None, im, t("fig05b.cbar"), width=0.20)
keys.block(None, [Patch(fc=EMPTY), zone_key()], [t("fig05b.uncovered"), t("map.zone_line")], handlelength=1.0, handleheight=0.8)
finish(fig, FIGS, "fig05b_layers_public", (), (int(m.sum()), int(np.ceil(RAW.dist_mg_hole_m.max()))))
print("fig5a, fig5b written")
