"""Year-0 contamination level of every 5 m cell, and the year-0 map.

Method decided 2026-12-03: Arup zones + measured locations keep their measured level.
  main map        cell with a Made Ground sampling location: measured level (highest of As, Pb, BaP);
                  other cells: the median level of the sampled locations of the same zone (provisional choice)
  comparison map  other cells take the level of the nearest sampled location in the same zone
Levels and their two lines come from 05_分区统计与空间检验/checks/level_points.csv (05_分区统计与空间检验/scripts/02_level_classification.py).
The zone of a location is the zone of the grid cell it falls in.
Cells of the 2019 pump station shaft are a structure, not soil.

Inputs (read only): data/grid_cells.csv, 05_分区统计与空间检验/checks/level_points.csv, 03_孔位定位核实/data/phase2_hole_coordinates.csv
Outputs: data/year0_cells.csv, checks/year0_summary.txt, checks/year0_points_in_grid.csv, figures/year0_map.png
No random numbers. Run after 01: D:/anaconda3/python.exe -X utf8 -I scripts/02_year0_state.py
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
os.makedirs(os.path.join(ROOT, "figures"), exist_ok=True)
LOG = open(os.path.join(ROOT, "checks", "year0_summary.txt"), "w", encoding="utf-8")


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.write(s + "\n")


CELL = 5.0
LV = ["low", "medium", "high"]
ZONES = ["North", "Central", "Texaco", "Breach"]
g = pd.read_csv(os.path.join(ROOT, "data", "grid_cells.csv")).fillna({"structure_2019": ""})
e0 = g.easting.iloc[0] - (g.col.iloc[0] + 0.5) * CELL
n0 = g.northing.iloc[0] - (g.row.iloc[0] + 0.5) * CELL
key = {(r, c): i for i, (r, c) in enumerate(zip(g.row, g.col))}

# ---------------------------------------------------------------- 1. sampled locations -> cells
p = pd.read_csv(os.path.join(BASE, "05_分区统计与空间检验", "checks", "level_points.csv"))
p["row"] = ((p.northing - n0) // CELL).astype(int)
p["col"] = ((p.easting - e0) // CELL).astype(int)
gi = []
for r, c, e, n in zip(p.row, p.col, p.easting, p.northing):
    if (r, c) in key:
        gi.append(key[(r, c)]); continue
    d = np.hypot(g.easting - e, g.northing - n)          # location on the boundary line: nearest cell
    gi.append(int(d.idxmin()) if d.min() <= 7.5 else -1)
p["grid_index"] = gi
p["grid_zone"] = [g.zone.iloc[i] if i >= 0 else "" for i in gi]
p["cell_id"] = [g.cell_id.iloc[i] if i >= 0 else "" for i in gi]
p["lv"] = p.level.map({v: k for k, v in enumerate(LV)})
p[["holes", "easting", "northing", "zone", "grid_zone", "cell_id", "level", "CN_ge_168", "TPH_ge_1000", "Asb"]].to_csv(
    os.path.join(ROOT, "checks", "year0_points_in_grid.csv"), index=False)
say("== 1. sampled Made Ground locations ==")
say("locations:", len(p), "; placed in a cell:", int((p.grid_index >= 0).sum()), "; not within 7.5 m of the grid:", list(p[p.grid_index < 0].holes))
say("zone differs from 05_分区统计与空间检验/hole_zone:", list(p[(p.grid_index >= 0) & (p.zone != p.grid_zone)].holes))
p = p[p.grid_index >= 0].copy()

# ---------------------------------------------------------------- 2. zone statistics (grid zone)
zt = p.pivot_table(index="grid_zone", columns="level", values="holes", aggfunc="count", fill_value=0).reindex(index=ZONES, columns=LV, fill_value=0)
share = zt.div(zt.sum(axis=1), axis=0)
median_level = {z: LV[int(np.argmax(share.loc[z].cumsum().to_numpy() >= 0.5))] for z in ZONES}
say("\n== 2. sampled locations per zone and level ==")
say(zt.assign(n=zt.sum(axis=1)).to_string())
say("share:", share.round(2).to_dict("index"))
say("median level per zone (used for cells without a sampling location):", median_level)

# ---------------------------------------------------------------- 3. cell states
meas = p.groupby("grid_index").agg(lv=("lv", "max"), holes=("holes", lambda s: ";".join(s)), CN=("CN_ge_168", "max"),
                                   TPH=("TPH_ge_1000", "max"), Asb=("Asb", "max"))
g["source"] = "zone"
g["level_main"] = g.zone.map(median_level)
g["holes"] = ""
for c in ("CN_ge_168", "TPH_ge_1000", "asbestos_detected"):
    g[c] = ""
g.loc[meas.index, "source"] = "measured"
g.loc[meas.index, "level_main"] = [LV[int(v)] for v in meas.lv]
g.loc[meas.index, "holes"] = meas.holes
g.loc[meas.index, "CN_ge_168"] = meas.CN.astype(int)
g.loc[meas.index, "TPH_ge_1000"] = meas.TPH.astype(int)
g.loc[meas.index, "asbestos_detected"] = meas.Asb.fillna(0).astype(int)
near = np.empty(len(g), dtype=object); near_hole = np.empty(len(g), dtype=object); near_d = np.zeros(len(g))
for z in ZONES:
    pz = p[p.grid_zone == z]
    m = (g.zone == z).to_numpy()
    d = np.hypot(g.easting.to_numpy()[m, None] - pz.easting.to_numpy()[None, :], g.northing.to_numpy()[m, None] - pz.northing.to_numpy()[None, :])
    j = d.argmin(axis=1)
    near[m] = pz.level.to_numpy()[j]; near_hole[m] = pz.holes.to_numpy()[j]; near_d[m] = d.min(axis=1)
g["level_nearest_in_zone"] = near
g["nearest_location"] = near_hole
g["nearest_distance_m"] = near_d.round(1)
g.loc[meas.index, "level_nearest_in_zone"] = g.loc[meas.index, "level_main"]
st = g.structure_2019 != ""
g.loc[st, ["level_main", "level_nearest_in_zone"]] = "structure"
for z in ZONES:
    for k, v in share.loc[z].items():
        g.loc[g.zone == z, "zone_share_" + k] = round(float(v), 3)
g.to_csv(os.path.join(ROOT, "data", "year0_cells.csv"), index=False)

say("\n== 3. cells ==")
say("cells:", len(g), "; measured:", int((g.source == "measured").sum()), "; structure:", int(st.sum()))
for col in ("level_main", "level_nearest_in_zone"):
    t = g.pivot_table(index="zone", columns=col, values="cell_id", aggfunc="count", fill_value=0).reindex(index=ZONES, columns=LV + ["structure"], fill_value=0)
    t.loc["all"] = t.sum()
    say("\n" + col + " (cells):"); say(t.to_string())
    say("area ha:", (t.loc["all"] * CELL * CELL / 1e4).round(2).to_dict())
say("\nnearest-location distance for unsampled cells: median %.1f m, p90 %.1f m, max %.1f m" % (
    g.nearest_distance_m[g.source == "zone"].median(), g.nearest_distance_m[g.source == "zone"].quantile(0.9), g.nearest_distance_m.max()))
LOG.close()

# ---------------------------------------------------------------- 4. figure
COL = {"low": "#f3ead7", "medium": "#e3a25a", "high": "#9c2f1f", "structure": "#8a8a8a"}
code = {"low": 0, "medium": 1, "high": 2, "structure": 3}
nr, nc = g.row.max() + 1, g.col.max() + 1
ext = (e0, e0 + nc * CELL, n0, n0 + nr * CELL)
zi = np.full((nr, nc), np.nan); zi[g.row, g.col] = g.zone.map({z: k for k, z in enumerate(ZONES)})
p2 = pd.read_csv(os.path.join(BASE, "03_孔位定位核实", "data", "phase2_hole_coordinates.csv"))
fig, axes = plt.subplots(1, 2, figsize=(11, 10.5), dpi=200)
for ax, col, title in zip(axes, ("level_main", "level_nearest_in_zone"),
                          ("(a) Zones with measured locations", "(b) Nearest measured location within each zone")):
    a = np.full((nr, nc), np.nan); a[g.row, g.col] = g[col].map(code)
    ax.imshow(a, origin="lower", extent=ext, cmap=ListedColormap([COL[k] for k in code]), vmin=-0.5, vmax=3.5, interpolation="nearest")
    ax.contour(np.nan_to_num(zi, nan=-1), levels=[-0.5, 0.5, 1.5, 2.5], colors="#333333", linewidths=0.6, extent=ext, origin="lower")
    ax.scatter(p.easting, p.northing, s=26, c=p.level.map(COL), edgecolors="black", linewidths=0.7, zorder=3)
    ax.scatter(p2.easting, p2.northing, s=14, marker="^", facecolors="none", edgecolors="#1f4e79", linewidths=0.7, zorder=3)
    for z in ZONES:
        m = g.zone == z
        ax.text(g.easting[m].mean(), g.northing[m].mean(), z, ha="center", va="center", fontsize=8, color="#222222",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.7))
    x0, y0 = ext[0] + 20, ext[2] + 25
    ax.plot([x0, x0 + 100], [y0, y0], color="black", lw=2); ax.text(x0 + 50, y0 + 8, "100 m", ha="center", fontsize=8)
    ax.set_title(title, fontsize=10, loc="left"); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
handles = [Patch(fc=COL["low"], ec="#999999", label="Low: below C4SL public open space (park)"),
           Patch(fc=COL["medium"], ec="#999999", label="Medium: up to C4SL commercial"),
           Patch(fc=COL["high"], ec="#999999", label="High: at or above C4SL commercial"),
           Patch(fc=COL["structure"], ec="#999999", label="Structure in 2019 (pump station shaft)"),
           Line2D([], [], marker="o", ls="", mfc="white", mec="black", ms=6, label="Phase 1 Made Ground sampling location (n = %d)" % len(p)),
           Line2D([], [], marker="^", ls="", mfc="none", mec="#1f4e79", ms=6, label="Phase 2 hole (not used for levels, n = %d)" % len(p2))]
fig.legend(handles=handles, loc="lower center", ncol=2, fontsize=8, frameon=False)
fig.suptitle("Year-0 level of Made Ground (arsenic, lead, benzo(a)pyrene), 5 m cells", fontsize=11, x=0.02, ha="left")
fig.subplots_adjust(left=0.02, right=0.98, top=0.94, bottom=0.09, wspace=0.02)
fig.savefig(os.path.join(ROOT, "figures", "year0_map.png"))
print("figure written")
