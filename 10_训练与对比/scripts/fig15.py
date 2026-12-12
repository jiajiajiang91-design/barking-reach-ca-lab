"""Figure 15 (step 4): where the error reduction of the neural cellular automaton comes from.

(a) inputs: layers and measured values, layers only, measured values only (04_scores_by_split.csv, methods nca, nca_layers, nca_seeds)
(b) neighbour exchange switched off and retrained (08_no_neighbour.csv)
(c) measured values removed at prediction (05_samples_removed.csv)
(d) permutation importance for the contamination level (05_importance.csv)
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig15.py [zh] [bare]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chainbase import *

VARIANT = [("nca", "fig12.c.both", "o", COL["nca"], 0.24), ("nca_layers", "fig12.c.layers", "^", BLUES[1], 0.0),
           ("nca_seeds", "fig12.c.samples", "v", "white", -0.24)]                    # as in figure 12 (c)
H = 260
fig = new300(H)
n = len(SCORE_ROWS)
hr = 5.6 * n

# ---------------------------------------------------------------- (a) inputs; (b) neighbour exchange switched off
XA, WA = 1, 101
XB, WB = 106, W - 107
ya = heading(fig, XA, 2, "a", tt("fig15.a"), WA, tt("fig15.a.sub", n=N_SPLITS))
yb = heading(fig, XB, 2, "b", tt("fig15.b", nb=NB_MAX), WB, tt("fig15.b.sub", n=N_SPLITS))
y0 = max(ya, yb) + 8
ax = axmm(fig, 33, y0, WA - 33, hr)
stripes(ax, n)
zero_line(ax)
lo, hi = 0, 0
for i, k in enumerate(SCORE_ROWS):
    for m, key, mk, fc, off in VARIANT:
        d = R[(R.method == m) & (R.outcome == k)].skill
        assert abs(d.mean() - SKILL.loc[m, k]) < 1e-5
        yy = n - 1 - i + off
        ax.plot([d.min(), d.max()], [yy, yy], color=COL["nca"], lw=0.7, alpha=0.5, solid_capstyle="butt")
        ax.plot(d.mean(), yy, mk, mfc=fc, mec=COL["nca"], ms=3.6, mew=0.6, ls="none", zorder=4, label=t(key) if i == 0 else None)
        lo, hi = min(lo, d.min()), max(hi, d.max())
rows_axis(ax, [ind(k) for k in SCORE_ROWS])
ax.set_xlim(lo - 0.05, hi + 0.05)
ax.set_xlabel(t("skill.x"))
ax.legend(loc="upper left", bbox_to_anchor=(-0.47, -0.30), ncol=3, fontsize=5.6, handletextpad=0.1, columnspacing=1.0, borderpad=0)

bx = axmm(fig, XB + 2, y0, 40, hr)
stripes(bx, n)
zero_line(bx)
for i, k in enumerate(SCORE_ROWS):
    yy = n - 1 - i
    a, b = NB_MAIN[k], NB_OFF[k]
    bx.plot([a, b], [yy + 0.16, yy - 0.16], color=INK2, lw=0.6, zorder=2)
    bx.plot(a, yy + 0.16, "o", color=COL["nca"], ms=3.6, mec="white", mew=0.35, zorder=4, ls="none", label=tt("fig15.b.on") if i == 0 else None)
    bx.plot(b, yy - 0.16, "o", mfc="white", mec=COL["nca"], ms=3.4, mew=0.8, zorder=4, ls="none", label=tt("fig15.b.off") if i == 0 else None)
    bx.text(1.16, yy, "%d" % NB_WINS[k], transform=bx.get_yaxis_transform(), ha="center", va="center", fontsize=6.2, color=INK)
bx.text(1.16, n - 0.4, tt("fig15.b.wins", n=N_SPLITS), transform=bx.get_yaxis_transform(), ha="center", va="bottom", fontsize=5.2, color=INK2, linespacing=1.15)
bx.set_ylim(-0.6, n - 0.4)
bx.set_yticks([])
bx.spines["left"].set_visible(False)
vals = [NB_MAIN[k] for k in SCORE_ROWS] + [NB_OFF[k] for k in SCORE_ROWS]
bx_lo, bx_hi = min(vals) - 0.04, max(vals) + 0.04
bx.set_xlim(bx_lo, bx_hi)
bticks = [v for v in (-0.1, 0.0, 0.1, 0.2, 0.3) if bx_lo <= v <= bx_hi] or [0.0, 0.2]
bx.set_xticks(bticks)
bx.set_xlabel(t("skill.x"))
bx.legend(loc="upper left", bbox_to_anchor=(-0.05, -0.30), ncol=1, fontsize=5.6, handletextpad=0.2, borderpad=0, labelspacing=0.3)
assert all(0 <= NB_WINS[k] <= N_SPLITS for k in SCORE_ROWS)
y = y0 + hr + 24

# ---------------------------------------------------------------- (c) measured values removed at prediction
y = heading(fig, 1, y, "c", tt("fig15.c"), W - 2, tt("fig15.c.sub", n=N_SPLITS))
cx = axmm(fig, 12, y + 2, 150, 9)
v = np.sort(RM.largest_change_log10.to_numpy())
assert len(v) == N_SPLITS
lv = np.log10(v)
ys, group = np.zeros(len(v)), []                                     # dots closer than 0.09 decades stacked
for j in range(len(v)):
    group = [g for g in group if lv[j] - lv[g] < 0.09] + [j]
    ys[j] = [0, 1, -1, 2, -2][(len(group) - 1) % 5] * 0.55
cx.scatter(v, ys, s=12, color=COL["nca"], edgecolor="white", linewidth=0.35, zorder=4)
ref = np.log10(2)
cx.axvline(ref, color=INK, lw=0.7, ls=(0, (3, 2)))
cx.text(ref * 1.12, 1.25, tt("fig15.c.ref", v=ref), ha="left", va="center", fontsize=5.6, color=INK)
cx.set_xscale("log")
cx.set_xlim(1e-5, 1)
cx.set_ylim(-1.6, 1.8)
cx.set_yticks([])
cx.spines["left"].set_visible(False)
cx.set_xticks([1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1])
cx.set_xticklabels(["0.00001", "0.0001", "0.001", "0.01", "0.1", "1"])
cx.xaxis.set_minor_locator(plt.NullLocator())
cx.grid(axis="x", color=GRID, lw=0.4)
cx.set_axisbelow(True)
cx.set_xlabel(tt("fig15.c.x"))
y = para(fig, 1, y + 2 + 9 + 11, tt("fig15.c.note", n=N_SPLITS, med=np.median(v), mx=v.max(), rm=RM_MAX), W - 2, size=5.8, color=INK) + 2

# ---------------------------------------------------------------- (d) permutation importance for the contamination level
IMP_RF = IMP[IMP.method == "rf"].set_index("layer").level
SPL = IMP[IMP.method == "nca"].set_index("layer").level_splits_positive
y = heading(fig, 1, y, "d", tt("fig15.d", a=IMP_NCA["d6_infilled"], b=IMP_NCA["zone"], k=len(IMP_NCA) - 2, c=IMP_NCA.iloc[2]), W - 2, tt("fig15.d.sub", n=N_SPLITS))
L = list(IMP_NCA.index)
nl = len(L)
hd = 3.5 * nl
dx = axmm(fig, 58, y + 5, 94, hd)
stripes(dx, nl)
for i, l in enumerate(L):
    yy = nl - 1 - i
    dx.barh(yy, IMP_NCA[l], height=0.6, color=COL["nca"], lw=0, label=t("m.nca") if i == 0 else None)
    dx.plot(IMP_RF[l], yy, MARK["rf"], color=COL["rf"], ms=3.4, mec="white", mew=0.35, ls="none", zorder=4, label=t("m.rf") if i == 0 else None)
    dx.text(1.04, yy, "%d" % SPL[l], transform=dx.get_yaxis_transform(), ha="center", va="center", fontsize=5.8, color=INK)
dx.text(1.04, nl - 0.45, tt("fig15.d.splits"), transform=dx.get_yaxis_transform(), ha="center", va="bottom", fontsize=5.4, color=INK2)
dx.axvline(0, color=INK, lw=0.6)
rows_axis(dx, [layer_name(l) for l in L], size=5.8)
allv = pd.concat([IMP_NCA, IMP_RF])
dx.set_xlim(allv.min() - 0.001, allv.max() + 0.002)
dx.set_xlabel(tt("fig15.d.x"))
dx.legend(loc="lower right", fontsize=5.6, handletextpad=0.3, borderpad=0.3, frameon=True, framealpha=1, edgecolor="none")
y = y + 5 + hd + 10

nb_all = [int(NB_WINS[k]) for k in SCORE_ROWS]
fill("fig15.finding", lay=SKILL.loc["nca_layers", "level"], both=SKILL.loc["nca", "level"], seed=signed(SKILL.loc["nca_seeds", "level"]),
     no_seed=("%+.3f" % REL["test_level_skill_no_seeds"]).replace("-", "−"), nb=NB_MAX, rm=RM_MAX, mx=v.max(),
     nb_lo=min(nb_all), nb_hi=max(nb_all), n=N_SPLITS)
finish(fig, FIGS, "fig15_source_of_gain")
print("fig15 written; height used %.0f of %d mm; median removed %.5f; neighbour off max %.4f" % (y, H, np.median(v), NB_MAX))
