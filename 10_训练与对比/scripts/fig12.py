"""Figure 12: site-wide maps of the four methods, where they differ, and what the trained CA relies on.

Reads data/maps_cells.csv, targets.csv and checks/04_scores_by_split.csv, 04_scores_summary.csv, 05_importance.csv, 06_map_groups.csv;
from folder 09, checks/08_associations.csv (the screening of figure 7).
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig12.py [zh] [bare]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figbase import *

MAPS = pd.read_csv(os.path.join(DATA, "maps_cells.csv"))
IMP = pd.read_csv(os.path.join(CHECKS, "05_importance.csv"))
GROUPS = pd.read_csv(os.path.join(CHECKS, "06_map_groups.csv")).set_index(["zone", "infilled_land"])
A27 = pd.read_csv(os.path.join(D_LAYERS, "checks", "08_associations.csv"))
H = 200                                                        # generous: the blank strip at the bottom is cropped when saving
fig = new(H)
R = SC[SC.scheme == "random"]

# the numbers stated on the figure
PCOL = ["p_" + m for m in METHODS]
inside, outside = GROUPS.loc[("Breach", "infilled")], GROUPS.loc[("Breach", "not infilled")]
gap = (GROUPS.p_nca - GROUPS.p_zone).abs()
by_layers = (SKILL.loc["nca_layers", SCORE_ROWS] - SKILL.loc["nca", SCORE_ROWS]).abs().max()
imp = IMP[IMP.method == "nca"].set_index("layer").level
imp_rf = IMP[IMP.method == "rf"].set_index("layer").level
order = imp.sort_values().index.tolist()
rest = imp[order[:-2]].abs().max()
rf_used = imp_rf[imp_rf > rest].sort_values(ascending=False).index.tolist()

# ---------------------------------------------------------------- (a) the four maps
mw = 22.0
mh = mw * MAP_RATIO
xb = 4 * (mw + 2.5) + 8
ya = heading(fig, 1, 2, "a", t("fig12.a", len(T), inside[PCOL].min(), inside[PCOL].max()), xb - 6, t("fig12.a.sub"))
yb = heading(fig, xb, 2, "b", t("fig12.b"), W - xb - 1)
ym = max(ya, yb) + 5.5
lev = T.level.to_numpy()
for i, m in enumerate(METHODS):
    ax = axmm(fig, 1 + i * (mw + 2.5), ym, mw, mh)
    im = site_map(ax, MAPS["%s_lev_ge_medium" % m].to_numpy(), SEQ, 0, 1)
    ax.scatter(T.easting[lev == 0], T.northing[lev == 0], s=3.2, facecolor="white", edgecolor=INK2, linewidth=0.3, zorder=6)
    ax.scatter(T.easting[lev >= 1], T.northing[lev >= 1], s=5, color=INK, edgecolor="white", linewidth=0.3, zorder=7)
    ax.text(0.5, 1.035, t("m." + m), transform=ax.transAxes, ha="center", va="bottom", fontsize=5.6 if ZH else 6.2, color=INK, fontweight="bold")
    ax.add_line(plt.Line2D([0.06, 0.94], [1.012, 1.012], transform=ax.transAxes, color=COL[m], lw=1.8, solid_capstyle="butt", clip_on=False))
    if i == 0:
        G.scalebar(ax, x=G.extent[0] + 5, y=G.extent[2] - 14)
cbar(fig, im, 2.5, ym + mh + 5, 30, t("fig12.p"), [0, 0.5, 1], ["0", "0.5", "1"])
fig.legend([plt.Line2D([0], [0], marker="o", ls="", mfc=INK, mec="white", ms=3.2), plt.Line2D([0], [0], marker="o", ls="", mfc="white", mec=INK2, mew=0.4, ms=2.8), Rectangle((0, 0), 1, 1, fc=STRUCT), zone_key()],
           [t("fig12.k.high"), t("fig12.k.low"), t("k.struct"), t("map.zone_line")], loc="upper left", bbox_to_anchor=(39 / W, 1 - (ym + mh + 3.5) / H), ncol=2, fontsize=5.5,
           handletextpad=0.2, columnspacing=0.8, handlelength=1.2, borderpad=0, borderaxespad=0)

# ---------------------------------------------------------------- (b) where the trained CA and the zone value differ
ax = axmm(fig, xb, ym, mw, mh)
diff = MAPS.nca_lev_ge_medium.to_numpy() - MAPS.zone_lev_ge_medium.to_numpy()
diff[M.sampled.to_numpy() == 1] = np.nan
im2 = site_map(ax, diff, DIV, -0.6, 0.6)
G.north(ax)
cbar(fig, im2, xb, ym + mh + 5, mw, t("fig12.b.bar"), [-0.5, 0, 0.5], ["−0.5", "0", "+0.5"])
para(fig, xb + mw + 3, ym + 1, t("fig12.b.note", outside.cells_without_sample, outside.p_zone, outside.p_nca, outside.sampled_locations, inside.p_zone, inside.p_nca), W - (xb + mw + 3) - 1, size=5.8)

# ---------------------------------------------------------------- (c) the trained CA with different inputs
yr = ym + mh + 17
xd = 76
yc = heading(fig, 1, yr, "c", t("fig12.c"), xd - 6)
yd = heading(fig, xd, yr, "d", t("fig12.d", len(order) - 2, rest), W - xd - 1)
y0 = max(yc, yd) + 6
n = len(SCORE_ROWS)
ax = axmm(fig, 27, y0, 40, 42)
stripes(ax, n)
ax.axvline(0, color=INK, lw=0.7)
ax.text(0, 1.0, t("m.site"), transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=5.6, color=INK)
VARIANT = [("nca", "fig12.c.both", "o", COL["nca"], 0.24), ("nca_layers", "fig12.c.layers", "^", BLUES[1], 0.0), ("nca_seeds", "fig12.c.samples", "v", "white", -0.24)]
for i, k in enumerate(SCORE_ROWS):
    for m, key, mk, fc, dy in VARIANT:
        d = R[(R.method == m) & (R.outcome == k)].skill
        yy = n - 1 - i + dy
        ax.plot([d.min(), d.max()], [yy, yy], color=COL["nca"], lw=0.6, alpha=0.45)
        ax.plot(d.mean(), yy, mk, mfc=fc, mec=COL["nca"], ms=3.6, mew=0.6, label=t(key) if i == 0 else None, zorder=4)
ax.plot([], [], color=COL["nca"], lw=0.6, alpha=0.45, label=t("skill.range"))
rows_axis(ax, [ind(k) for k in SCORE_ROWS], size=5.8)
ax.set_xlabel(t("skill.x"), fontsize=6.5)
ax.legend(loc="upper left", bbox_to_anchor=(-0.62, -0.33), fontsize=5.6, handletextpad=0.2, labelspacing=0.3, columnspacing=1.0, borderpad=0, ncol=2)

# ---------------------------------------------------------------- (d) the layers the trained models rely on
hd = 3.0 * len(order)
ax = axmm(fig, xd + 37, y0, 34, hd)
stars = A27[(A27.unit_of_analysis.str.contains("cell")) & (A27.observable_at_0p05 == "yes")].groupby("variable").indicator.nunique()
ax.axvline(0, color=INK, lw=0.7)
for i, l in enumerate(order):
    if i % 2 == 0:
        ax.axhspan(i - 0.5, i + 0.5, color="#f5f5f5", lw=0)
    ax.plot(imp_rf[l], i - 0.16, MARK["rf"], color=COL["rf"], ms=3.6, mec="white", mew=0.35, label=t("m.rf") if i == 0 else None)
    ax.plot(imp[l], i + 0.16, MARK["nca"], color=COL["nca"], ms=3.6, mec="white", mew=0.35, label=t("m.nca") if i == 0 else None)
ax.set_yticks(range(len(order)))
ax.set_yticklabels([layer_name(l) for l in order], fontsize=5.4)
ax.set_ylim(-0.6, len(order) - 0.4)
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.set_xlabel(t("fig12.d.x"), fontsize=6.0, linespacing=1.2)
ax.legend(loc="lower right", fontsize=5.6, handletextpad=0.2, labelspacing=0.3)
ax2 = axmm(fig, xd + 74, y0, W - (xd + 74) - 1, hd)
ax2.set_xlim(-0.6, 7.6)
ax2.set_ylim(-0.6, len(order) - 0.4)
for i, l in enumerate(order):
    for q in range(7):
        ax2.add_patch(Rectangle((q + 0.08, i - 0.3), 0.84, 0.6, fc=INK2 if q < int(stars.get(l, 0)) else "#e4e4e4", ec="none"))
ax2.axis("off")
ax2.text(3.5, len(order) - 0.2, t("fig12.d.sq"), ha="center", va="bottom", fontsize=5.4, color=INK2, linespacing=1.15)
para(fig, xd, y0 + hd + 12.5, t("fig12.d.note"), W - xd - 1)

finish(fig, FIGS, "fig12_comparison", (), (outside.cells_without_sample, outside.p_zone, outside.p_nca, outside.sampled_locations,
                                            signed(SKILL.loc["nca_seeds", "level"]), by_layers, len(order) - 2, rest))
print("fig12 written; Breach outside infilled land: %d cells, zone %.2f, trained CA %.2f; layers only within %.3f; other layers within %.4f" % (outside.cells_without_sample, outside.p_zone, outside.p_nca, by_layers, rest))
