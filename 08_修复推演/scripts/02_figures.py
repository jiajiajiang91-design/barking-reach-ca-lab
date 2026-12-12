"""Working figures of the trial run.

figures/trial_snapshots.png  year-0 needs on the two maps, and the year in which each cell is finished
                             (design scenario, comparison map, cover soil 10,000 m3 per year)
figures/trial_curves.png     finished area by year at 10,000 m3 per year; years to finish against cover soil per year
checks/snapshot_counts.csv   cell counts behind the three maps

Inputs: data/year0_needs.csv, data/run_cells.csv, data/yearly.csv, checks/run_summary.csv, 06_网格与起始状态/data/year0_cells.csv
Run after 01_run_ca.py: D:/anaconda3/python.exe -X utf8 -I scripts/02_figures.py
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
os.makedirs(os.path.join(ROOT, "figures"), exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
INK, GRID = "#333333", "#d9d9d9"
COL = {"plant": "#bfe3d6", "cover": "#e3a25a", "shed": "#257de0", "structure": "#8a8a8a"}
LAB = {"plant": "no finding: plant", "cover": "cover 600 mm", "shed": "PAH only: shed", "structure": "structure in 2019"}
SER = {"baseline": "#257de0", "main": "#f47230", "nearest": "#00b894"}

A = pd.read_csv(os.path.join(BASE, "06_网格与起始状态", "data", "year0_cells.csv"), keep_default_na=False)
Y0 = pd.read_csv(os.path.join(ROOT, "data", "year0_needs.csv"), keep_default_na=False)
RC = pd.read_csv(os.path.join(ROOT, "data", "run_cells.csv"), keep_default_na=False, dtype={"supply": str})
Y = pd.read_csv(os.path.join(ROOT, "data", "yearly.csv"), keep_default_na=False, dtype={"supply": str})
R = pd.read_csv(os.path.join(ROOT, "checks", "run_summary.csv"), keep_default_na=False, dtype={"supply_m3_per_year": str})
nr, nc = A.row.max() + 1, A.col.max() + 1
ST = A[A.structure_2019 != ""]
KEYS = ["plant", "cover", "shed", "structure"]


def need_grid(column):
    g = np.full((nr, nc), np.nan)
    for k, key in enumerate(KEYS[:3]):
        m = Y0[column] == key
        g[Y0.row[m], Y0.col[m]] = k
    g[ST.row, ST.col] = 3
    return g


fig, ax = plt.subplots(1, 3, figsize=(11, 6.2))
cm = ListedColormap([COL[k] for k in KEYS]); counts = []
for a, (column, title) in zip(ax[:2], [("need_main", "Year 0, main map"), ("need_nearest", "Year 0, comparison map")]):
    a.imshow(need_grid(column), origin="lower", cmap=cm, vmin=-0.5, vmax=3.5, interpolation="nearest")
    a.set_title(title, loc="left", color=INK); a.set_axis_off()
    for k in KEYS[:3]:
        counts.append(dict(map=column, category=k, cells=int((Y0[column] == k).sum())))
ax[0].legend(handles=[Patch(color=COL[k], label=LAB[k]) for k in KEYS], loc="lower left", frameon=False, fontsize=8)
sel = RC[(RC.scenario == "design") & (RC["map"] == "nearest") & (RC.supply == "10000")]
T = int(sel.finished_year.max())
g = np.full((nr, nc), np.nan); g[sel.row, sel.col] = sel.finished_year
seq = plt.get_cmap("YlGnBu")(np.linspace(0.15, 0.95, T))
im = ax[2].imshow(g, origin="lower", cmap=ListedColormap(seq), norm=BoundaryNorm(np.arange(0.5, T + 1), T), interpolation="nearest")
ax[2].scatter(ST.col, ST.row, s=2, color=COL["structure"], marker="s")
ax[2].set_title("Year finished: design, comparison map,\ncover soil 10,000 m3 per year", loc="left", color=INK); ax[2].set_axis_off()
cb = fig.colorbar(im, ax=ax[2], ticks=range(1, T + 1), shrink=0.5, pad=0.02); cb.outline.set_visible(False); cb.set_label("year")
for yv, n in sel.finished_year.value_counts().sort_index().items():
    counts.append(dict(map="finished_year design nearest 10000", category=int(yv), cells=int(n)))
pd.DataFrame(counts).to_csv(os.path.join(ROOT, "checks", "snapshot_counts.csv"), index=False)
fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(os.path.join(ROOT, "figures", "trial_snapshots.png"), dpi=200); plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.2))
a = ax[0]
for key, lab in (("baseline", "baseline: cover everywhere"), ("main", "design, main map"), ("nearest", "design, comparison map")):
    y = Y[(Y.supply == "10000") & ((Y.scenario == "baseline") if key == "baseline" else ((Y.scenario == "design") & (Y["map"] == key) & (Y.rate == "slow")))]
    a.plot([0] + y.year.tolist(), [0] + y.finished_ha.tolist(), color=SER[key], lw=2, marker="o", ms=4, label=lab)
a.set_xlabel("year"); a.set_ylabel("finished area, ha"); a.set_title("Cover soil 10,000 m3 per year", loc="left", color=INK)
a.grid(axis="y", color=GRID, lw=0.6); a.set_axisbelow(True); a.legend(frameon=False, loc="lower right")
a = ax[1]
for key, lab in (("baseline", "baseline"), ("main", "design, main map"), ("nearest", "design, comparison map")):
    q = R[(R.supply_m3_per_year != "all") & ((R.scenario == "baseline") if key == "baseline" else ((R.scenario == "design") & (R["map"] == key) & (R.rate == "slow")))]
    a.plot(q.supply_m3_per_year.astype(float) / 1000, q.finished_year, color=SER[key], lw=2, marker="o", ms=4, label=lab)
a.set_xscale("log"); a.set_xticks([5, 10, 20, 50]); a.set_xticklabels(["5", "10", "20", "50"]); a.minorticks_off()
a.set_xlabel("cover soil arriving per year, thousand m3"); a.set_ylabel("years until every cell is finished")
a.set_title("Years against cover soil per year", loc="left", color=INK); a.set_ylim(0, None); a.yaxis.set_major_locator(MaxNLocator(integer=True))
a.grid(axis="y", color=GRID, lw=0.6); a.set_axisbelow(True); a.legend(frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(ROOT, "figures", "trial_curves.png"), dpi=200); plt.close(fig)
print("figures written")
