"""Figures 1-3: what was measured, how the concentrations are distributed, and how much two measured values differ.

Input : data/samples_clean.csv, checks/03_completeness.csv, checks/03_noise_by_scale.csv (written by 03_clean.py)
Output: figures/fig01_completeness, fig02_distributions, fig03_noise_by_scale (.png 300 dpi and .pdf)
Every number on the figures, including those in the finding sentences, is computed here from those files. No random numbers.
Text: figtext.py. Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig01_03.py [zh] [bare]
"""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, CHECKS, FIGS, criteria
from figstyle import plt, INK, INK2, GRID, BLUES, LEVELS, NEUTRAL, MM
from figlang import t, finish

T = pd.read_csv(os.path.join(DATA, "samples_clean.csv"))
MG = T[T.strata == "MG"]
CRIT = criteria()
CONC = ["As", "Pb", "CN", "BaP", "TPH"]                       # the five concentrations the models predict


def tested(k):
    """Values of indicator k in the Made Ground samples and the flag 'below detection limit'."""
    x = MG[k].dropna()
    return x.to_numpy(), (MG.loc[x.index, k + "_bdl"] == 1).to_numpy()


def pct(share):
    return int(round(100 * share))


# ---- fig 1: completeness of the six indicators the models use ----
C = pd.read_csv(os.path.join(CHECKS, "03_completeness.csv")).set_index("variable")
count = {}
for k in CONC:
    v, b = tested(k)
    count[k] = (int((~b).sum()), int(b.sum()), len(MG) - len(v))
    assert count[k] == (int(C.loc[k, "detected"]), int(C.loc[k, "below_detection_limit"]), int(C.loc[k, "not_tested"]))
count["asb"] = (int((MG.asb_detected == 1).sum()), int((MG.asb_detected == 0).sum()), int(MG.asb_detected.isna().sum()))
assert count["asb"][2] == int(C.loc["asb_detected", "not_tested"]) and count["As"][1] == 0 and count["Pb"][1] == 0

fig, ax = plt.subplots(figsize=(118 * MM, 40 * MM))
for i, (k, (det, bdl, nt)) in enumerate(count.items()):
    left = 0
    for n, colour, ink in ((det, BLUES[4], "white"), (bdl, BLUES[1], INK), (nt, NEUTRAL, INK2)):
        if n:
            ax.barh(i, n, left=left, height=0.64, color=colour, edgecolor="white", linewidth=0.8)
            if n >= 9:
                ax.text(left + n / 2, i, str(n), ha="center", va="center", fontsize=6, color=ink)
        left += n
    if 0 < nt < 9:
        ax.text(len(MG) + 2, i, t("fig01.nt_n", nt), ha="left", va="center", fontsize=5.8, color=INK2)
ax.set_yticks(range(len(count)))
ax.set_yticklabels([t("ind." + k) for k in count])
ax.invert_yaxis()
ax.set_xlim(0, len(MG))
ax.set_xticks([0, 50, 100, 150, len(MG)])
ax.set_xlabel(t("fig01.x"))
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (BLUES[4], BLUES[1], NEUTRAL)], [t("fig01.detected"), t("fig01.bdl"), t("fig01.nt")],
          loc="upper left", bbox_to_anchor=(-0.02, -0.36), ncol=3, handlelength=1.0, handleheight=0.8, columnspacing=1.4, borderaxespad=0)
finish(fig, FIGS, "fig01_completeness", (len(MG),), tuple(pct(count[k][1] / (count[k][0] + count[k][1])) for k in ("CN", "BaP")))

# ---- fig 2: every sample on one concentration axis, with the screening levels ----
PARK, COMM = "POSpark", ("commercial", "Arup commercial GAC")
assert "TPH" not in CRIT and all(PARK in CRIT[k] for k in ("As", "Pb", "BaP")) and list(CRIT["CN"]) == ["Arup commercial GAC"]
fig, ax = plt.subplots(figsize=(108 * MM, 66 * MM))
share = {}
for i, k in enumerate(CONC):
    v, b = tested(k)
    spread = ((np.arange(len(v)) * 0.6180339887) % 1 - 0.5) * 0.56          # fixed vertical offsets so that the dots do not hide each other
    ax.axhspan(i - 0.45, i + 0.45, color="#f6f6f6", zorder=0)
    ax.scatter(v[~b], i + spread[~b], s=5, color=BLUES[4], alpha=0.6, linewidth=0, zorder=2)
    ax.scatter(v[b], i + spread[b], s=5, facecolor="none", edgecolor=BLUES[3], linewidth=0.4, zorder=2)
    ax.plot([np.median(v)] * 2, [i - 0.38, i + 0.38], color=INK, lw=1.2, zorder=4)
    for name, level in CRIT.get(k, {}).items():
        ax.plot([level] * 2, [i - 0.45, i + 0.45], color=LEVELS[1] if name == PARK else LEVELS[2], lw=1.0, ls="-" if name == PARK else (0, (3, 1.6)), zorder=3)
        share[k, name == PARK] = pct((v >= level).mean())
    text = t("fig02.both", share[k, True], share[k, False]) if (k, True) in share else t("fig02.commercial", share[k, False]) if (k, False) in share else t("fig02.none")
    ax.text(1.03, i, text, transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=6, color=INK, linespacing=1.3)
    ax.text(-0.03, i, t("fig02.row", t("ind." + k), len(v), pct(b.mean())), transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=6.3, color=INK2,
            linespacing=1.25)
ax.text(1.03, -0.62, t("fig02.share"), transform=ax.get_yaxis_transform(), ha="left", va="bottom", fontsize=6, color=INK2, linespacing=1.25)
ax.set_xscale("log")
ax.set_xlim(0.03, 30000)
ax.set_xticks([0.1, 1, 10, 100, 1000, 10000])
ax.set_xticklabels(["0.1", "1", "10", "100", "1,000", "10,000"])
ax.set_ylim(len(CONC) - 0.5, -0.5)
ax.set_yticks([])
ax.set_xlabel(t("fig02.x"))
ax.grid(axis="x", color=GRID, lw=0.5)
ax.set_axisbelow(True)
ax.spines["left"].set_visible(False)
dot = dict(marker="o", ls="", ms=3)
ax.legend([plt.Line2D([0], [0], color=BLUES[4], **dot), plt.Line2D([0], [0], mfc="none", mec=BLUES[3], mew=0.5, **dot), plt.Line2D([0], [0], color=INK, lw=1.2),
           plt.Line2D([0], [0], color=LEVELS[1], lw=1.0), plt.Line2D([0], [0], color=LEVELS[2], lw=1.0, ls=(0, (3, 1.6)))],
          [t("fig02.detected"), t("fig02.bdl"), t("fig02.median"), t("fig02.park"), t("fig02.comm")], loc="upper left", bbox_to_anchor=(-0.3, -0.2), ncol=1,
          handlelength=1.6, labelspacing=0.35, borderaxespad=0)
finish(fig, FIGS, "fig02_distributions", (), tuple(share[k, True] for k in ("As", "Pb", "BaP")))

# ---- fig 3: do the nearest two locations differ less than any two locations of the same zone? ----
N = pd.read_csv(os.path.join(CHECKS, "03_noise_by_scale.csv")).set_index("variable")
ROWS = ["As", "Pb", "BaP", "TPH"]                             # total cyanide left out: its median difference inside a zone is 0 (see README 4.6)
assert N.loc["CN", "nearest_location_same_zone"] == 0 and N.loc[ROWS, "n_nearest"].nunique() == 1 and N.loc[ROWS, "n_same_zone"].nunique() == 1
near, anyp = 10 ** N.loc[ROWS, "nearest_location_same_zone"], 10 ** N.loc[ROWS, "any_two_locations_same_zone"]      # log10 difference -> ratio
fig, ax = plt.subplots(figsize=(118 * MM, 40 * MM))
for i, k in enumerate(ROWS):
    ax.plot([near[k], anyp[k]], [i, i], color=INK2, lw=0.7, zorder=2)
    ax.scatter(near[k], i, s=30, color=BLUES[4], edgecolor="white", linewidth=0.8, zorder=4, label=t("fig03.nearest", N.loc[k, "n_nearest"]) if i == 0 else None)
    ax.scatter(anyp[k], i, s=30, facecolor="none", edgecolor=INK, linewidth=0.9, zorder=5,
               label=t("fig03.any", "{:,}".format(int(N.loc[k, "n_same_zone"]))) if i == 0 else None)
    lo, hi = sorted([(near[k], BLUES[5]), (anyp[k], INK)])
    ax.annotate("×%.1f" % lo[0], (lo[0], i), xytext=(-5, 0), textcoords="offset points", ha="right", va="center", fontsize=6, color=lo[1])
    ax.annotate("×%.1f" % hi[0], (hi[0], i), xytext=(5, 0), textcoords="offset points", ha="left", va="center", fontsize=6, color=hi[1])
ax.set_xscale("log")
ax.set_xlim(1.3, 9)
ax.set_xticks([1.5, 2, 3, 4, 5, 6, 8])
ax.set_xticklabels(["×%g" % f for f in (1.5, 2, 3, 4, 5, 6, 8)])
ax.xaxis.set_minor_locator(plt.NullLocator())
ax.set_yticks(range(len(ROWS)))
ax.set_yticklabels([t("ind." + k) for k in ROWS])
ax.set_ylim(len(ROWS) - 0.5, -0.5)
ax.set_xlabel(t("fig03.x"))
ax.grid(axis="x", color=GRID, lw=0.5)
ax.set_axisbelow(True)
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.legend(loc="upper left", bbox_to_anchor=(-0.02, -0.3), ncol=1, handletextpad=0.3, labelspacing=0.4, borderaxespad=0)
finish(fig, FIGS, "fig03_noise_by_scale", (), (N.nearest_distance_median_m.iloc[0], near["As"], anyp["As"], near["BaP"], anyp["BaP"]))
print("figures 1-3 written to", FIGS)
