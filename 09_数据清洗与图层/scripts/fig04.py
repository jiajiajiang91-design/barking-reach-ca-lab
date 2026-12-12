"""Figure 4: the measured indicators at the holes, written as numbers between 0 and 1.

Input : 06_网格与起始状态/data/grid_cells.csv, data/holes_clean.csv, data/holes_encoded.csv (Phase 1), data/phase2_holes_clean.csv (Phase 2),
        data/encoding_table.csv
Output: figures/fig04_measured_points (.png 300 dpi and .pdf)
Circles are Phase 1 holes (2020), squares Phase 2 holes (2022, inside the footprints of the demolished buildings). The unit is the hole
(139), not the 5 m cell (133). Phase 2 values use the scale stored in data/encoding_table.csv. The figure only draws values already in those
files; the numbers in the titles and in the finding are counted here. No interpolation. No random numbers.
Text: figtext.py. Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig04.py [zh] [bare]
"""
import os
import sys
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, FIGS, D_GRID, criteria
from figstyle import plt, panel_titles, mark, Grid, KeyRow, INK, INK2, SEQ, LEVELS, DETECT, ZONE_ORDER, ZONE_TINT, MM
from figlang import t, finish

CONC = ["As", "Pb", "CN", "BaP", "TPH"]
NORM = [k + "_n" for k in CONC]
SEQ4 = LinearSegmentedColormap.from_list("seq_from_012", [SEQ(0.12 + 0.88 * i / 63) for i in range(64)])      # lowest value still visible on the site fill
MARK = {"P1": "o", "P2": "s"}
OPEN = dict(facecolor="white", edgecolor="#9a9a9a", linewidth=0.5)                                             # below detection limit / not detected

G = Grid(os.path.join(D_GRID, "data", "grid_cells.csv"))
H1 = pd.read_csv(os.path.join(DATA, "holes_clean.csv")).merge(pd.read_csv(os.path.join(DATA, "holes_encoded.csv"))[["hole_id"] + NORM], on="hole_id")
H2 = pd.read_csv(os.path.join(DATA, "phase2_holes_clean.csv"))
ENC = pd.read_csv(os.path.join(DATA, "encoding_table.csv")).set_index("variable")
for k in CONC:
    lo, hi = np.log10(ENC.loc[k, "scale_min"]), np.log10(ENC.loc[k, "scale_max"])
    H2[k + "_n"] = (np.log10(H2[k]) - lo) / (hi - lo)
P = pd.concat([H1.assign(phase="P1"), H2.assign(phase="P2")], ignore_index=True)
CRIT = criteria()
LEVEL = {k: ("park", CRIT[k]["POSpark"]) for k in ("As", "Pb", "BaP")} | {"CN": ("comm", CRIT["CN"]["Arup commercial GAC"])}   # level marked by the ring
print("fig4: Phase 1 holes %d, Phase 2 holes %d; Phase 2 values outside 0-1: %d" % (len(H1), len(H2), int(((H2[NORM] < 0) | (H2[NORM] > 1)).sum().sum())))


def num(v):
    return "{:,.0f}".format(v) if v >= 10 else "%g" % v


fig, axes = plt.subplots(2, 4, figsize=(174 * MM, 180 * MM))
flat = axes.ravel()

# (a) zones and holes
ax = flat[0]
G.base(ax)
G.show(ax, G.df.zone.map({z: i for i, z in enumerate(ZONE_ORDER)}).to_numpy(float), ListedColormap(ZONE_TINT), vmin=-0.5, vmax=3.5)
for ph, d in P.groupby("phase"):
    ax.scatter(d.easting, d.northing, s=3.2 if ph == "P1" else 5, marker=MARK[ph], color=INK, linewidth=0, zorder=5)
for z in ZONE_ORDER:                                           # zone names outside the outline, clear of the holes
    d = G.df[G.df.zone == z]
    if z in ("North", "Central"):
        y = d.northing.mean()
        ax.text(d[(d.northing - y).abs() < 10].easting.max() + 12, y, t("zone." + z), ha="left", va="center", fontsize=6.5, color=INK, zorder=6)
    else:
        y = d.northing.min()
        ax.text(d[d.northing < y + 20].easting.min(), y - 12, t("zone." + z), ha="left", va="top", fontsize=6.5, color=INK, zorder=6)
G.coords(ax)
panel_titles(ax, "a", t("fig04.a"), t("fig04.a.sub", len(H1), len(H2)))

# (b)-(f) concentrations
for n, k in enumerate(CONC):
    ax = flat[n + 1]
    G.base(ax)
    for ph, d in P[P[k].notna()].groupby("phase"):
        v, bdl = d[k + "_n"].clip(0, 1), d[k + "_bdl"] == 1
        ax.scatter(d.easting[bdl], d.northing[bdl], s=7, marker=MARK[ph], zorder=5, **OPEN)
        o = np.argsort(v[~bdl].to_numpy())                     # highest values drawn last
        xs, ys, vs = d.easting[~bdl].to_numpy()[o], d.northing[~bdl].to_numpy()[o], v[~bdl].to_numpy()[o]
        sc = ax.scatter(xs, ys, s=10 + 26 * vs, marker=MARK[ph], c=vs, cmap=SEQ4, vmin=0, vmax=1, edgecolor="white", linewidth=0.35, zorder=6)
        if k in LEVEL:
            ab = ((d[k] >= LEVEL[k][1]) & ~bdl).to_numpy()
            ax.scatter(d.easting[ab], d.northing[ab], s=10 + 26 * v[ab] + 16, marker=MARK[ph], facecolor="none", edgecolor=INK, linewidth=0.8, zorder=7)
    rng = (num(ENC.loc[k, "scale_min"]), num(ENC.loc[k, "scale_max"]))
    panel_titles(ax, "bcdef"[n], t("ind." + k), t("fig04.sub." + LEVEL[k][0], *rng, num(LEVEL[k][1])) if k in LEVEL else t("fig04.sub.none", *rng))
    if n == 0:
        G.scalebar(ax, x=G.extent[0] + 10, y=G.extent[2] - 22)
        G.north(ax)

# (g) asbestos
ax = flat[6]
G.base(ax)
A = P[P.asb_detected.notna()]
for ph, d in A.groupby("phase"):
    yes = d.asb_detected == 1
    ax.scatter(d.easting[~yes], d.northing[~yes], s=7, marker=MARK[ph], zorder=5, **OPEN)
    ax.scatter(d.easting[yes], d.northing[yes], s=14, marker=MARK[ph], color=DETECT, edgecolor="white", linewidth=0.35, zorder=6)
panel_titles(ax, "g", t("fig04.g"), t("fig04.g.sub", int((A.asb_detected == 1).sum()), len(A)))

# (h) level
ax = flat[7]
G.base(ax)
for ph, d in P.groupby("phase"):
    for lv, size in ((0, 9), (1, 18), (2, 28)):
        m = d.level == lv
        ax.scatter(d.easting[m], d.northing[m], s=size, marker=MARK[ph], color=LEVELS[lv], edgecolor="white", linewidth=0.35, zorder=5 + lv)
panel_titles(ax, "h", t("fig04.h"), t("fig04.h.sub", *(int((P.level == i).sum()) for i in range(3))))

# keys: one headed block per group of panels
fig.subplots_adjust(left=0.065, right=0.995, top=0.94, wspace=0.06, hspace=0.24, bottom=0.135)
keys = KeyRow(fig, 0.065, 0.125)
keys.block(t("fig04.k.hole"), [mark(mfc=INK, mec="none"), mark("s", mfc=INK, mec="none")], [t("fig04.p1"), t("fig04.p2")])
keys.colourbar(t("fig04.k.conc"), sc, t("fig04.cbar"))
keys.block(" ", [mark(mfc="white", mec="#9a9a9a", mew=0.5), mark(ms=6, mfc="none", mec=INK, mew=0.8)], [t("fig04.bdl"), t("fig04.ring")])
keys.block(t("fig04.k.asb"), [mark(ms=4.2, mfc=DETECT, mec="white", mew=0.35), mark(mfc="white", mec="#9a9a9a", mew=0.5)], [t("fig04.det"), t("fig04.nd")])
keys.block(t("fig04.k.level"), [mark(ms=m, mfc=LEVELS[i], mec="white", mew=0.35) for i, m in ((0, 3.4), (1, 4.6), (2, 5.6))],
           [t("fig04.low"), t("fig04.med"), t("fig04.high")])

worse = P[P.level >= 1]
ringed = {k: P[(P[k] >= LEVEL[k][1]) & (P[k + "_bdl"] != 1)] for k in ("As", "Pb", "CN")}   # holes drawn with a ring
share = [v for k in ringed for v in (int((ringed[k].zone == "Breach").sum()), len(ringed[k]))]
assert all(2 * share[i] > share[i + 1] for i in (0, 2, 4)), share                 # the finding says: more than half in Dagenham Breach
finish(fig, FIGS, "fig04_measured_points", (len(P),), (len(worse), int((worse.zone == "Breach").sum()), *share))
print("fig4 written")
