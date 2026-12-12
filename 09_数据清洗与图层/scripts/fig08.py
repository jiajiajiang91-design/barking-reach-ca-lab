"""Figure 8 (for the paper): the measured contamination level, three recorded or observed disturbance variables, and the rank
correlation of every tested variable of that kind with the measured indicators.

Panels a-d are maps of values already in data/ (no interpolation). Panel e shows every signed test of checks/08_associations.csv
whose variable belongs to the groups 'Recorded disturbance' or 'Fill material observed' of the layer catalogue; nothing is
selected by result. A variable that could not be tested (checks/08_not_testable.csv) keeps its row, marked 'n/t'.

Input : 06_网格与起始状态/data/grid_cells.csv, data/cells_all.csv, data/holes_clean.csv, data/layers_cells.csv, data/layer_catalogue.csv,
        checks/08_associations.csv, checks/08_not_testable.csv
Output: figures/fig08_data_layers_relations (.png 300 dpi and .pdf)
The numbers in the finding are counted here from the same tables. No random numbers.
Text: figtext.py; layer names: data/layer_catalogue.csv. Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig08.py [zh] [bare]
"""
import os
import sys
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, CHECKS, FIGS, D_GRID
from figstyle import plt, panel_label, matrix, columns_on_top, mark, Grid, zone_key, INK, INK2, DIV, SEQ, LEVELS, MM, EMPTY, INFILL
from figlang import t, finish, note, layer_name

G = Grid(os.path.join(D_GRID, "data", "grid_cells.csv"))
LOC = pd.read_csv(os.path.join(DATA, "cells_all.csv"))                       # the sampled locations
H1 = pd.read_csv(os.path.join(DATA, "holes_clean.csv"))
LC = pd.read_csv(os.path.join(DATA, "layers_cells.csv"), low_memory=False)
CATALOGUE = pd.read_csv(os.path.join(DATA, "layer_catalogue.csv"))
TESTS = pd.read_csv(os.path.join(CHECKS, "08_associations.csv"))
UNTESTED = pd.read_csv(os.path.join(CHECKS, "08_not_testable.csv"))
assert (LC.cell_id.to_numpy() == G.df.cell_id.to_numpy()).all()
GREY, OPEN = "#bdbdbd", "#8a8a8a"
INDICATORS = ["As", "Pb", "CN", "BaP", "TPH", "asb_detected", "level"]
HEIGHT = 96                                                                 # mm

fig = plt.figure(figsize=(174 * MM, HEIGHT * MM))
gs = fig.add_gridspec(1, 5, width_ratios=[1, 1, 1, 1, 1.85], wspace=0.06, left=0.01, right=0.79, top=0.915, bottom=0.31)
ax = [fig.add_subplot(gs[0, i]) for i in range(4)]


def key(a, handles, labels, heading=None):
    a.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.0, -0.03), fontsize=5.8, handletextpad=0.35, labelspacing=0.25, borderpad=0, borderaxespad=0,
             title=heading, title_fontsize=5.8, alignment="left")


def paint(a, yes, colour):
    G.show(a, np.where(yes, 1.0, np.nan), ListedColormap([colour]))


# (a) measured contamination level at the sampled locations
G.base(ax[0])
phase1 = LOC.phase.str.contains("P1")
for lv, size in ((0, 5), (1, 11), (2, 18)):
    for m, marker in ((phase1, "o"), (~phase1, "s")):
        d = LOC[m & (LOC.level == lv)]
        ax[0].scatter(d.easting, d.northing, s=size, marker=marker, color=LEVELS[lv], edgecolor="white", linewidth=0.3, zorder=5 + lv)
panel_label(ax[0], "a", t("fig08.a"), size=7)
key(ax[0], [mark(ms=ms, mfc=LEVELS[i], mec="white", mew=0.3) for i, ms in ((0, 2.6), (1, 3.4), (2, 4.2))] + [mark("s", ms=2.8, mfc=INK2, mec="white", mew=0.3)],
    [t("fig08.low"), t("fig08.medium"), t("fig08.high"), t("fig08.p2")], t("fig08.a.key", len(LOC)))
G.scalebar(ax[0], x=G.extent[0] + 8, y=G.extent[2] - 16)

# (b) black, ashy Made Ground seen in the Phase 1 holes, over the recorded railway lines
G.base(ax[1])
paint(ax[1], LC[["d6_rail_1916", "d6_rail_1939", "d6_rail_1966"]].max(axis=1).to_numpy(float) == 1, GREY)
no, yes = H1[H1.black_ashy_mg == 0], H1[H1.black_ashy_mg == 1]
ax[1].scatter(no.easting, no.northing, s=6, facecolor="white", edgecolor=OPEN, linewidth=0.45, zorder=5)
ax[1].scatter(yes.easting, yes.northing, s=9, color=INK, edgecolor="white", linewidth=0.3, zorder=6)
panel_label(ax[1], "b", t("fig08.b"), size=7)
key(ax[1], [mark(ms=3, mfc=INK, mec="white", mew=0.3), mark(ms=2.8, mfc="white", mec=OPEN, mew=0.45), Patch(fc=GREY)],
    [t("fig08.observed"), t("fig08.not_observed"), t("fig08.rail")], t("fig08.b.key", len(no) + len(yes)))

# (c) infilled land
G.base(ax[2])
paint(ax[2], LC.d6_infilled.to_numpy(float) == 1, INFILL)
ax[2].scatter(LOC.easting, LOC.northing, s=1.6, color=INK, linewidth=0, zorder=5)
panel_label(ax[2], "c", t("fig08.c"), size=7)
key(ax[2], [Patch(fc=INFILL), mark(ms=1.6, mfc=INK, mec="none"), zone_key()], [t("fig08.infilled"), t("fig08.location"), t("map.zone_line")])

# (d) period of first reclamation, same colours as fig 5a (a): earliest lightest
G.base(ax[3])
periods = [c for c in CATALOGUE.loc[CATALOGUE.layer == "bb_fill_age", "classes"].iloc[0].split(";") if c]
colours = [SEQ(x) for x in np.linspace(0.12, 1.0, len(periods))]
paint(ax[3], LC.bb_fill_age.isna(), EMPTY)
G.show(ax[3], LC.bb_fill_age.map({c: i for i, c in enumerate(periods)}).to_numpy(float), ListedColormap(colours), vmin=-0.5, vmax=len(periods) - 0.5)
paint(ax[3], LC.bb_excav_2_4m.to_numpy(float) == 1, INK)
panel_label(ax[3], "d", t("fig08.d"), size=7)
key(ax[3], [Patch(fc=c) for c in colours] + [Patch(fc=INK), Patch(fc=EMPTY)],
    ["1721–1862", "1897–1920", "1920–1940", t("fig05a.after1940"), t("fig08.excav"), t("fig08.unclassified")])
G.north(ax[3], x=G.extent[1] - 25, y=G.extent[3] - 60)

# (e) every tested variable of the two groups against the indicators
rows = CATALOGUE[CATALOGUE.group.isin(["Recorded disturbance", "Fill material observed"]) & (CATALOGUE.kind != "category") & (CATALOGUE.test_against_indicators == "yes")]
order = list(rows.layer)
d = TESTS[TESTS.signed & TESTS.variable.isin(order)]


def pivot(values):
    return d.assign(v=values).pivot(index="variable", columns="indicator", values="v").reindex(index=order, columns=INDICATORS)


R, star, inside = pivot(d.effect), pivot(d.p_adjusted < 0.05).eq(True), pivot(d.p_within_zone_adjusted < 0.05).eq(True)
fig.canvas.draw()
slot, maps = gs[0, 4].get_position(fig).translated(0.012, 0), ax[3].get_position()    # maps: the box of a map as drawn
y0 = maps.y0 - 9 / HEIGHT
a = fig.add_axes([slot.x0, y0, slot.width, maps.y1 - y0 - 17 / HEIGHT])               # room for the slanted column names under the panel title
im = matrix(a, R, DIV, -1, 1, star, inside, size=5.2)
for v, c in set(zip(UNTESTED.variable, UNTESTED.indicator)):
    if v in order and c in INDICATORS:
        a.text(INDICATORS.index(c), order.index(v), "n/t", ha="center", va="center", fontsize=4.8, color="#9a9a9a")
columns_on_top(a, [t("ind." + k) for k in INDICATORS], size=5.8)
a.yaxis.tick_right()
a.set_yticklabels([layer_name(q) for q in rows.itertuples()], fontsize=5.8)
fig.text(slot.x0, maps.y1 + 0.02 * maps.height, "(e)  " + t("fig08.e"), ha="left", va="bottom", fontsize=7, color=INK)        # level with the titles of (a)-(d)
cax = fig.add_axes([slot.x0, y0 - 5.5 / HEIGHT, 0.10, 1.3 / HEIGHT])
cb = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=[-1, 0, 1])
cb.outline.set_visible(False)
cb.ax.tick_params(length=2, labelsize=5.8)
fig.text(slot.x0 + 0.108, y0 - 4.9 / HEIGHT, t("corr.short"), fontsize=5.8, color=INK2, va="center")
note(fig, slot.x0, y0 - 11.5 / HEIGHT, 0.99 - slot.x0, t("corr.star"), t("fig08.outline"), t("fig08.nt"))

tested = R.notna().any(axis=1)
assert [v for v in order if star.loc[v].all()] == ["d6_infilled"]
finish(fig, FIGS, "fig08_data_layers_relations", (), (len(order), int(tested.sum()), R.loc["d6_infilled", "level"], int((tested & ~star.any(axis=1)).sum())))
print("fig8 rows: %d; locations: %d; Phase 1 holes in (b): %d" % (len(order), len(LOC), len(no) + len(yes)))
