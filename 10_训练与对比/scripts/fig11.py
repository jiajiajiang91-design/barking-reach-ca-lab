"""Figure 11: the four methods at held-out locations: skill, predicted against measured, and the binary variables.

Reads data/cv_predictions.csv, targets.csv and checks/04_scores_by_split.csv, 04_scores_summary.csv, 04_pairs.csv, 04_rank_agreement.csv.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig11.py [zh] [bare]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figbase import *
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

P = pd.read_csv(os.path.join(DATA, "cv_predictions.csv"))
CONC_TICKS = {"As": (10, 100, 1000, 10000), "Pb": (10, 100, 1000, 10000), "CN": (1, 10, 100), "BaP": (0.1, 1, 10, 100), "TPH": (100, 1000)}
BIN_NAME = {"asb_detected": "ind.asb_detected", "lev_ge_medium": "lev.ge", "lev_high": "lev.high"}
H = 215                                                        # generous: the blank strip at the bottom is cropped when saving
fig = new(H)
pos = pd.Series(np.arange(len(T)), index=T.cell_id)
R = SC[SC.scheme == "random"]
n_splits = R.groupby(["repeat", "fold"]).ngroups
pairs = PAIRS[(PAIRS.scheme == "random") & (PAIRS.method == "nca")].set_index(["against", "outcome"]).splits_where_method_is_better
below = [k for k in SCORE_ROWS if SKILL.loc["rule_ca", k] < 0]   # indicators for which the rule-based CA is worse than the whole-site value
wins = pairs["rule_ca"][below] if len(below) else pairs["rule_ca"]
level = SKILL["level"]


def chip_text(ax, x, y, m, size=5.6, **kw):
    """Name of a method with a square in its colour in front."""
    ax.plot(x, y, "s", color=COL[m], ms=3.2, clip_on=False)
    ax.text(x + 1.6, y, t("m." + m), fontsize=size, color=INK, va="center", **kw)


# ---------------------------------------------------------------- (a) skill of the four methods
ya = heading(fig, 1, 2, "a", t("fig11.a", len(SCORE_ROWS) - len(below)), W - 2, t("skill.def"))
y0 = ya + 9.5
ax = axmm(fig, 33, y0, 62, 40)
off = {"zone": 0.27, "rule_ca": 0.09, "rf": -0.09, "nca": -0.27}
n = len(SCORE_ROWS)
stripes(ax, n)
ax.axvline(0, color=INK, lw=0.7)
ax.text(0, 1.0, t("m.site"), transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=5.6, color=INK)
for i, k in enumerate(SCORE_ROWS):
    for m in METHODS:
        d = R[(R.method == m) & (R.outcome == k)].skill
        yy = n - 1 - i + off[m]
        ax.plot([d.min(), d.max()], [yy, yy], color=COL[m], lw=0.7, alpha=0.55, solid_capstyle="butt")
        ax.plot(d.mean(), yy, MARK[m], color=COL[m], ms=3.6, mec="white", mew=0.35, label=t("m." + m) if i == 0 else None, zorder=4)
rows_axis(ax, [ind(k) for k in SCORE_ROWS])
r_m = R[R.method.isin(METHODS)].skill
ax.set_xlim(min(-0.45, float(r_m.min()) - 0.05), max(0.62, float(r_m.max()) + 0.05))
ax.set_xlabel(t("skill.x"))
ax.legend(loc="upper left", bbox_to_anchor=(-0.50, -0.31), ncol=4, fontsize=5.8, handletextpad=0.1, columnspacing=1.2, borderpad=0)

tb = axmm(fig, 99, y0, 72, 40)                                  # the same rows: in how many splits the trained CA has the lower error
tb.set_xlim(0, 72)
tb.set_ylim(-0.6, n - 0.4)
tb.axis("off")
stripes(tb, n)
OTHERS = ["rule_ca", "zone", "rf"]
tb.text(0, n + 0.55, t("fig11.wins", n_splits), fontsize=5.8, color=INK2, va="bottom", linespacing=1.2)
for j, m in enumerate(OTHERS):
    tb.text(12 + j * 24, n - 0.35, t("m." + m), fontsize=5.6, color=INK, ha="center", va="bottom", fontweight="bold")
    tb.plot([2 + j * 24, 22 + j * 24], [n - 0.42, n - 0.42], color=COL[m], lw=1.6, solid_capstyle="butt", clip_on=False)
    for i, k in enumerate(SCORE_ROWS):
        v = int(pairs[m][k])
        tb.text(12 + j * 24, n - 1 - i, "%d" % v, fontsize=6.2, color=INK, ha="center", va="center", fontweight="bold" if v >= n_splits - 1 else "normal")
rule = R[R.method == "rule_ca"].skill
ya_end = para(fig, 1, y0 + 40 + 18, t("fig11.a.note", n_splits, signed(rule.min()), "%.2f" % rule.max(), n_splits - pairs["zone"]["CN"], n_splits), W - 2)

# ---------------------------------------------------------------- (b) predicted against measured, trained CA
p1 = P[(P.scheme == "random") & (P.repeat == 1)]
rho = {c: {m: spearmanr(p1[p1.method == m]["pred_" + c], Y[pos[p1[p1.method == m].cell_id].to_numpy(), j])[0] for m in ("nca", "rf", "zone")} for j, c in enumerate(CONT)}
shown = [rho[c]["nca"] for c in CONT]
yb = heading(fig, 1, ya_end + 3, "b", t("fig11.b", min(shown), max(shown)), W - 2, t("fig11.b.sub", p1[p1.method == "nca"].cell_id.nunique()))
sw = 26.0
for j, c in enumerate(CONT):
    ax = axmm(fig, 12 + j * (sw + 7.4), yb + 5, sw, sw)
    d = p1[p1.method == "nca"]
    tr = Y[pos[d.cell_id].to_numpy(), j]
    pr = d["pred_" + c].to_numpy()
    bdl = T[c + "_bdl"].to_numpy()[pos[d.cell_id].to_numpy()] == 1
    lo, hi = min(tr.min(), pr.min()) - 0.15, max(tr.max(), pr.max()) + 0.15
    ax.plot([lo, hi], [lo, hi], color=AXIS, lw=0.7, zorder=1)
    ax.scatter(tr[~bdl], pr[~bdl], s=7, color=COL["nca"], edgecolor="white", linewidth=0.3, zorder=3)
    ax.scatter(tr[bdl], pr[bdl], s=7, facecolor="white", edgecolor=COL["nca"], linewidth=0.5, zorder=3)
    tk = [np.log10(v) for v in CONC_TICKS[c]]
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_ticks(tk)
        axis.set_ticklabels(["$10^{%d}$" % round(v) for v in tk])
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_aspect("equal")
    ax.grid(color=GRID, lw=0.4)
    ax.set_axisbelow(True)
    ax.set_xlabel(t("fig11.b.x"))
    if j == 0:
        ax.set_ylabel(t("fig11.b.y"))
    ax.text(0.04, 0.97, "\n".join("ρ = %.2f  %s" % (rho[c][m], t("m." + m)) for m in ("nca", "rf", "zone")), transform=ax.transAxes, fontsize=4.6, va="top", color=INK, linespacing=1.25)
    ax.text(0.5, 1.04, ind(c), transform=ax.transAxes, ha="center", va="bottom", fontsize=6.6, color=INK)

# ---------------------------------------------------------------- (c) the binary variables
auc = RANK.loc[BIN]
pr_all = P[P.scheme == "random"]
jm_idx = NC + BIN.index("lev_ge_medium")
pooled_lev_auc = {m: roc_auc_score(Y[pos[pr_all[pr_all.method == m].cell_id].to_numpy(), jm_idx], pr_all[pr_all.method == m]["pred_lev_ge_medium"].to_numpy()) for m in METHODS}
nca_round_aucs = [roc_auc_score(Y[pos[g.cell_id].to_numpy(), jm_idx], g["pred_lev_ge_medium"].to_numpy()) for _, g in pr_all[pr_all.method == "nca"].groupby("repeat")]
yc = heading(fig, 1, yb + 5 + sw + 12, "c", t("fig11.c", auc.loc["lev_ge_medium", "nca"], auc.loc["asb_detected", "nca"]), W - 2, t("fig11.c.sub"))
bins = np.array([0, 0.1, 0.2, 0.35, 0.5, 0.7, 1.0001])
rw = 24.0
for j, b in enumerate(BIN):
    ax = axmm(fig, 12 + j * (rw + 5), yc + 5, rw, rw)
    ax.plot([0, 1], [0, 1], color=AXIS, lw=0.7)
    for m in METHODS:
        d = pr_all[pr_all.method == m]
        pr = d["pred_" + b].to_numpy()
        tr = Y[pos[d.cell_id].to_numpy(), NC + j]
        k = np.digitize(pr, bins) - 1
        groups = [q for q in range(len(bins) - 1) if (k == q).sum() >= 10]
        ax.plot([pr[k == q].mean() for q in groups], [tr[k == q].mean() for q in groups], color=COL[m], lw=0.9, marker=MARK[m], ms=3, mec="white", mew=0.3)
    ax.set_xlim(-0.03, 1.03)
    ax.set_ylim(-0.03, 1.03)
    ax.set_aspect("equal")
    ax.set_xticks([0, 0.5, 1])
    ax.set_yticks([0, 0.5, 1])
    ax.grid(color=GRID, lw=0.4)
    ax.set_axisbelow(True)
    ax.set_xlabel(t("fig11.c.x"))
    if j == 0:
        ax.set_ylabel(t("fig11.c.y"))
    else:
        ax.set_yticklabels([])
    ax.text(0.5, 1.04, t(BIN_NAME[b]), transform=ax.transAxes, ha="center", va="bottom", fontsize=6.4, color=INK)

xa = 104                                                        # table of AUC: one row per method, one column per variable
ta = axmm(fig, xa, yc + 5, W - xa - 1, rw)
ta.set_xlim(0, W - xa - 1)
ta.set_ylim(len(METHODS) - 0.4, -1.9)
ta.axis("off")
ta.text(0, -0.62, t("fig11.auc", n_splits), fontsize=5.8, color=INK2, va="bottom")
XA = [34, 48, 62]
for x, b in zip(XA, BIN):
    ta.text(x, -0.62, wrapped(fig, t(BIN_NAME[b]), 15.5, 5.4, balance=False), fontsize=5.4, color=INK, ha="center", va="bottom", linespacing=1.1)
for i, m in enumerate(METHODS[::-1]):
    if i % 2 == 0:
        ta.axhspan(i - 0.5, i + 0.5, color="#f5f5f5", lw=0)
    chip_text(ta, 1.5, i, m)
    for x, b in zip(XA, BIN):
        ta.text(x, i, "%.2f" % auc.loc[b, m], fontsize=6.2, color=INK, ha="center", va="center")
para(fig, xa, yc + 5 + rw + 2, t("fig11.auc.note", pooled_lev_auc["nca"],
                                 pooled_lev_auc["rule_ca"], pooled_lev_auc["zone"], pooled_lev_auc["rf"]), W - xa - 1)

conc = RANK.loc[CONT, "nca"]
all_wins = pairs["rule_ca"]
finish(fig, FIGS, "fig11_held_out", (), (int(pairs["rf"]["level"]), int(pairs["rule_ca"]["Pb"]), n_splits, signed(level.nca), signed(level.rule_ca), signed(level.zone), signed(level.rf),
                                          auc.loc["lev_ge_medium", "nca"], conc.min(), conc.max()))
print("fig11 written; rule-based CA above 0 for", len(SCORE_ROWS) - len(below), "; trained CA better in", all_wins.tolist(), "of", n_splits)
