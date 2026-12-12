"""Figure 14 (steps 1-3): premise of the nearest-sample rule; the rule-based and the neural cellular automaton in cross-validation.

Reads 09_数据清洗与图层/checks/03_noise_by_scale.csv and 10_训练与对比/checks/04_scores_by_split.csv, 04_scores_summary.csv, 04_pairs.csv (through chainbase.py).
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig14.py [zh] [bare]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chainbase import *

near, anyt = NS.nearest_location_same_zone, NS.any_two_locations_same_zone
nn, na = int(NS.n_nearest.iloc[0]), "{:,}".format(int(NS.n_same_zone.iloc[0]))
H = 200
fig = new300(H)

# ---------------------------------------------------------------- (a) nearest pair against any pair in the same zone
y = heading(fig, 1, 2, "a", tt("fig14.a", plo=PADJ[DRAWN].min(), phi=PADJ[DRAWN].max()), W - 2,
            tt("fig14.a.sub", nn=nn, sp=SPACING, na=na, nv=len(NS), cn=100 * NS.share_of_locations_below_detection_limit["CN"], cnr=10 ** near["CN"]))
assert near["CN"] == 0 and anyt["CN"] == 0
n = len(DRAWN)
ax = axmm(fig, 30, y + 3, 110, 6.2 * n)
stripes(ax, n)
for i, k in enumerate(DRAWN):
    yy = n - 1 - i
    a, b = 10 ** near[k], 10 ** anyt[k]
    ax.plot([a, b], [yy, yy], color=INK2, lw=0.8, zorder=2)
    ax.plot(a, yy, "o", color=INK, ms=4.2, zorder=4, label=tt("fig14.near", n=nn) if i == 0 else None)
    ax.plot(b, yy, "o", mfc="white", mec=INK, mew=0.9, ms=4.2, zorder=4, label=tt("fig14.any", n=na) if i == 0 else None)
    left, right = (a, b) if a < b else (b, a)
    ax.text(left / 1.045, yy, "×%.1f" % left, ha="right", va="center", fontsize=5.8, color=INK if left == a else INK2)
    ax.text(right * 1.045, yy, "×%.1f" % right, ha="left", va="center", fontsize=5.8, color=INK if right == a else INK2)
    ax.text(1.03, yy, "%.2f" % PADJ[k], transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=6.0, color=INK)
ax.text(1.03, n - 0.45, tt("fig14.p"), transform=ax.get_yaxis_transform(), ha="left", va="bottom", fontsize=5.8, color=INK2)
rows_axis(ax, [ind(k) for k in DRAWN])
ax.set_xscale("log")
ax.set_xlim(1.4, 9)
TICKS = [1.5, 2, 3, 4, 5, 6, 8]
ax.set_xticks(TICKS)
ax.set_xticklabels(["×%g" % v for v in TICKS])
ax.xaxis.set_minor_locator(plt.NullLocator())
ax.grid(axis="x", color=GRID, lw=0.4)
ax.set_axisbelow(True)
ax.set_xlabel(tt("fig14.a.x"))
ax.legend(loc="upper left", bbox_to_anchor=(-0.24, -0.42), ncol=2, fontsize=5.8, handletextpad=0.2, columnspacing=2.0, borderpad=0)
y = y + 3 + 6.2 * n + 17

# ---------------------------------------------------------------- (b) error reduction; (c) splits with the lower error
XB, WB = 1, 101
XC, WC = 106, W - 107
LEAD_WINS = PR.splits_where_method_is_better[PR.splits_where_method_is_better > N_SPLITS // 2]
OTHER_WINS = PR.splits_where_method_is_better[PR.splits_where_method_is_better <= N_SPLITS // 2]
yb = heading(fig, XB, y, "b", tt("fig14.b", k=len(SCORE_ROWS) - len(BELOW)), WB)
yc = heading(fig, XC, y, "c", tt("fig14.c", k=len(LEAD_WINS), olo=int(OTHER_WINS.min()), ohi=int(OTHER_WINS.max()), ok=len(OTHER_WINS)), WC)
y0 = max(yb, yc) + 4
n = len(SCORE_ROWS)
hb = 5.6 * n
ax = axmm(fig, 33, y0, WB - 33, hb)
stripes(ax, n)
zero_line(ax)
for i, k in enumerate(SCORE_ROWS):
    for m, off in (("rule_ca", 0.15), ("nca", -0.15)):
        d = R[(R.method == m) & (R.outcome == k)].skill
        range_dot(ax, d, n - 1 - i + off, COL[m], MARK[m], label=t("m." + m) if i == 0 else None)
        assert abs(d.mean() - SKILL.loc[m, k]) < 1e-5
rows_axis(ax, [ind(k) for k in SCORE_ROWS])
shown = R[R.method.isin(["rule_ca", "nca"])].skill
x_lo, x_hi = float(shown.min()) - 0.08, float(shown.max()) + 0.08
ax.set_xlim(x_lo, x_hi)
cand_ticks = [-0.4, -0.2, 0.0, 0.2, 0.4, 0.6]
use_ticks = [v for v in cand_ticks if x_lo <= v <= x_hi] or [0.0, 0.3]
ax.set_xticks(use_ticks)
ax.set_xticklabels([("%+.1f" % v).replace("-", "−") if v else "0" for v in use_ticks])
ax.set_xlabel(t("skill.x"))
ax.legend(loc="upper left", bbox_to_anchor=(-0.42, -0.30), ncol=2, fontsize=5.8, handletextpad=0.2, columnspacing=1.6, borderpad=0)

tb = axmm(fig, XC + 2, y0, WC - 4, hb)
stripes(tb, n)
for i, k in enumerate(SCORE_ROWS):
    yy = n - 1 - i
    p = PR.loc[k]
    a, b = int(p.splits_where_method_is_better), int(p.splits_where_other_is_better)
    assert a + b == N_SPLITS
    tb.barh(yy, a, height=0.56, color=COL["nca"], lw=0, label=tt("fig14.c.nca") if i == 0 else None)
    tb.barh(yy, b, left=a, height=0.56, color=COL["rule_ca"], lw=0, label=tt("fig14.c.rule") if i == 0 else None)
    if a:
        tb.text(a / 2, yy, "%d" % a, ha="center", va="center", fontsize=5.8, color="white", fontweight="bold")
    if b:
        tb.text(a + b / 2, yy, "%d" % b, ha="center", va="center", fontsize=5.8, color="white", fontweight="bold")
tb.set_ylim(-0.6, n - 0.4)
tb.set_yticks([])
tb.spines["left"].set_visible(False)
tb.set_xlim(0, N_SPLITS)
tb.set_xticks([0, 5, 10, 15])
tb.set_xlabel(tt("fig14.c.x", n=N_SPLITS))
tb.legend(loc="upper left", bbox_to_anchor=(0, -0.30), ncol=1, fontsize=5.8, handlelength=1.2, handletextpad=0.4, borderpad=0, labelspacing=0.3)
y = para(fig, 1, y0 + hb + 19, tt("fig14.bc.sub", r=N_REPEATS, n=N_SPLITS) + ("" if ZH else " ") + t("skill.def"), W - 2)

fill("fig14.finding", sp=SPACING, k=len(SCORE_ROWS) - len(BELOW), pb=int(PR.splits_where_method_is_better["Pb"]), n=N_SPLITS)
finish(fig, FIGS, "fig14_premise_and_rule")
print("fig14 written; height used %.0f of %d mm; adjusted p %s" % (y, H, PADJ[DRAWN].round(3).tolist()))
