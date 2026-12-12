"""Figures 6 and 7: rank correlation among the measured indicators, and between the candidate variables and the indicators.

Input : checks/08_indicator_correlation.csv, checks/08_associations.csv (written by 08_associations.py); data/layer_catalogue.csv
Output: figures/fig06_indicator_correlation, fig07_variable_indicator (.png 300 dpi and .pdf)
The figures only draw numbers already in those files; the numbers in the titles and findings are read from the same tables. No random numbers.
Fig 6 shows the nine indicators that bear on the choice of model targets; PCB 118 stays in the csv.
Text: figtext.py; layer names: data/layer_catalogue.csv. Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig06_07.py [zh] [bare]
"""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, CHECKS, FIGS
from figstyle import plt, matrix, columns_on_top, title_above_ticks, INK2, DIV, MM, GREYS
from figlang import t, finish, note, layer_name
from figtext import TEXT

CATALOGUE = pd.read_csv(os.path.join(DATA, "layer_catalogue.csv")).set_index("layer")
INDICATORS = ["As", "Pb", "CN", "BaP", "TPH", "asb_detected", "level"]


def name(variable):
    return t("var." + variable) if "var." + variable in TEXT else layer_name(CATALOGUE.loc[variable])


def colourbar(fig, im, label, **where):
    cb = fig.colorbar(im, ticks=[-1, -0.5, 0, 0.5, 1], **where)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=2, labelsize=6)
    cb.set_label(label, fontsize=6.5)


# ---- fig 6: indicator x indicator ----
IC = pd.read_csv(os.path.join(CHECKS, "08_indicator_correlation.csv"))
ORDER = ["As", "Pb", "CN", "BaP", "BaA", "BbF", "DBA", "TPH", "asb_detected"]          # the four PAHs side by side
PAH = ["BaP", "BaA", "BbF", "DBA"]
R = IC.pivot(index="a", columns="b", values="rho").loc[ORDER, ORDER]
n_holes = IC[IC.a.isin(ORDER) & IC.b.isin(ORDER)].n.unique()
assert len(n_holes) == 1
fig, ax = plt.subplots(figsize=(112 * MM, 84 * MM))
im = matrix(ax, R.where(np.tril(np.ones(R.shape, bool), -1)).iloc[1:, :-1], DIV, -1, 1)
ax.set_yticklabels([t("ind." + k) for k in ORDER[1:]])
ax.set_xticklabels([t("ind." + k) for k in ORDER[:-1]], rotation=40, ha="right", rotation_mode="anchor")
colourbar(fig, im, t("corr.rho"), ax=ax, fraction=0.035, pad=0.03)
box = ax.get_position()
note(fig, box.x0 + 0.42 * box.width, box.y1 - 0.01, 0.58 * box.width, t("corr.colour"))                # in the empty upper triangle
pah = [R.loc[a, b] for i, a in enumerate(PAH) for b in PAH[i + 1:]]
finish(fig, FIGS, "fig06_indicator_correlation", (int(n_holes[0]),), (min(pah), max(pah), R.loc["As", "Pb"]))

# ---- fig 7: variable x indicator ----
A = pd.read_csv(os.path.join(CHECKS, "08_associations.csv"))
ranked, classed = A[A.signed], A[~A.signed]                   # Spearman for ordered and yes-no variables; eta squared or Cramer's V for classes
rows, rows_c = list(dict.fromkeys(ranked.variable)), list(dict.fromkeys(classed.variable))


def table(d, value, p, index):
    M = d.pivot(index="variable", columns="indicator", values=value).reindex(index=index, columns=INDICATORS)
    S = d.assign(s=d[p] < 0.05).pivot(index="variable", columns="indicator", values="s").reindex(index=index, columns=INDICATORS).eq(True)
    return M, S


Ma, Sa = table(ranked, "effect", "p_adjusted", rows)
Mz, Sz = table(ranked, "effect_within_zone", "p_within_zone_adjusted", rows)
Mc, Sc = table(classed, "effect", "p_adjusted", rows_c)
H = 5.2 * (len(rows) + len(rows_c)) + 50                      # mm
fig = plt.figure(figsize=(174 * MM, H * MM))
gs = fig.add_gridspec(2, 3, height_ratios=[len(rows), len(rows_c)], width_ratios=[1, 1, 0.035], hspace=0.16, wspace=0.06, left=0.215, right=0.935,
                      top=1 - 24 / H, bottom=14 / H)
a1, a2, a3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 0])
im = matrix(a1, Ma, DIV, -1, 1, Sa)
matrix(a2, Mz, DIV, -1, 1, Sz)
matrix(a3, Mc, GREYS, 0, 1, Sc)
a1.set_yticklabels([name(v) for v in rows])
a2.set_yticklabels([])
a3.set_yticklabels([name(v) for v in rows_c])
a3.set_xticklabels([])
per_sample = ranked.groupby("variable", sort=False).unit_of_analysis.first().reindex(rows).eq("Made Ground sample")
assert per_sample.iloc[:int(per_sample.sum())].all()          # the per-sample rows come first
for ax, key in ((a1, "fig07.a"), (a2, "fig07.b")):
    columns_on_top(ax, [t("ind." + k) for k in INDICATORS])
    ax.axhline(per_sample.sum() - 0.5, color=INK2, lw=0.6)
    title_above_ticks(fig, ax, "(%s)  %s" % (key[-1], t(key)))
a3.text(0.0, 1.0 + 0.35 / len(rows_c), "(c)  " + t("fig07.c"), transform=a3.transAxes, ha="left", va="bottom", fontsize=7.5)
colourbar(fig, im, t("corr.rho"), cax=fig.add_subplot(gs[0, 2]))
n = ranked.groupby(ranked.unit_of_analysis.eq("Made Ground sample")).n.agg(["min", "max"])
box = a2.get_position()
note(fig, box.x0, a3.get_position().y1, box.width, t("corr.colour"), t("corr.star"), t("fig07.units", n.loc[True, "min"], n.loc[True, "max"], n.loc[False, "min"],
                                                                                         n.loc[False, "max"]))
all_seven = [v for v in rows if Sa.loc[v].all()]
assert set(all_seven) == {"d6_infilled", "lidar_dtm_mean_mOD"}
finish(fig, FIGS, "fig07_variable_indicator", (len(rows) + len(rows_c),), (Ma.loc["d6_infilled", "level"], int(Sz.loc["d6_infilled"].sum()),
                                                                           int(Sz.loc["lidar_dtm_mean_mOD"].sum())))
print("fig6: %d holes per pair; fig7 rows: %d + %d" % (n_holes[0], len(rows), len(rows_c)))
