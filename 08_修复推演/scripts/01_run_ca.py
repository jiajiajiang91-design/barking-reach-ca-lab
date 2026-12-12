"""Trial run of the cellular automaton: two scenarios run from two year-0 maps until every cell is finished.
The number of years is a result of each run; no horizon is set. Parameters: data/parameters.csv

Year 0, per 5 m soil cell (from 07_场地污染全貌/checks/hole_groups.csv, placed on the grid of folder 06):
  cover   a finding in a group for which the Environment Agency matrix lists cover systems and no biopile-type
          method (heavy metals, asbestos, cyanides, PCBs)
  shed    a PAH finding and no finding in the groups above (biopile-type treatment listed in the matrix)
  plant   neither; petroleum hydrocarbons at the hazardous-waste line alone are recorded and left in place
  main map: cells with a sampling location keep its findings, other cells take the majority of their zone
  comparison map: other cells take the findings of the nearest location in the same zone

Scenarios
  baseline  every soil cell receives the 600 mm cover (Arup's measure for soft landscaping, applied to the whole park)
  design    cover only on "cover" cells; "shed" cells are treated under a shed for a number of years derived from
            the measured benzo(a)pyrene concentration, then planted; "plant" cells are planted in year 1
Cover soil arrives at a given volume per year (several values are run, none is chosen). Each year the cells next
to finished cells are covered first, then north to south.

Inputs (read only): data/parameters.csv, 06_网格与起始状态/data/year0_cells.csv, 07_场地污染全貌/checks/hole_groups.csv
Outputs: data/year0_needs.csv, data/yearly.csv, data/run_cells.csv, checks/run_summary.csv, checks/zone_need_shares.csv,
         checks/shed_years_by_location.csv, checks/run_log.txt, 参数表.md
No random numbers. Run: D:/anaconda3/python.exe -X utf8 -I scripts/01_run_ca.py
"""
import math
import os
import numpy as np
import pandas as pd
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
for sub in ("data", "checks"):
    os.makedirs(os.path.join(ROOT, sub), exist_ok=True)
LOG = open(os.path.join(ROOT, "checks", "run_log.txt"), "w", encoding="utf-8")


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.write(s + "\n")


# ---------------------------------------------------------------- parameters
P = pd.read_csv(os.path.join(ROOT, "data", "parameters.csv"), keep_default_na=False).set_index("key")
with open(os.path.join(ROOT, "参数表.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write("# 参数表（由 `scripts/01_run_ca.py` 从 `data/parameters.csv` 生成）\n\n| 参数 | 值 | 单位 | 状态 | 出处或说明 |\n|---|---|---|---|---|\n")
    for k, r in P.iterrows():
        f.write("| `%s` | %s | %s | %s | %s |\n" % (k, r.value, r.unit, r.status, r.source))
CELL = float(P.value["cell_m"]); AREA = CELL * CELL
VOL = AREA * float(P.value["cover_thickness_m"])                 # cover soil per cell, m3
TARGET = float(P.value["bap_target_mg_per_kg"])
RATE = {"slow": -math.log(1 - float(P.value["decay_reduction_24m_lower"])) / 2,
        "fast": -math.log(1 - float(P.value["decay_reduction_24m_upper"])) / 2}
PLANT_Y = int(P.value["planting_years"]); COVER_Y = int(P.value["cover_years"])
assert PLANT_Y == 1 and COVER_Y == 1, "the run assumes one-year planting and cover steps"
WORKS = float(P.value["works_distance_m"])
SUPPLY = P.value["cover_supply_m3_per_year"].split(";")
COVER_G = P.value["cover_groups"].split(";"); SHED_G = P.value["shed_group"]
YMAX = int(P.value["years_max"])
say("cover soil per cell: %.1f m3; decay rate per year: slow %.3f, fast %.3f" % (VOL, RATE["slow"], RATE["fast"]))

# ---------------------------------------------------------------- grid and findings
C = pd.read_csv(os.path.join(BASE, "06_网格与起始状态", "data", "year0_cells.csv"), keep_default_na=False)
C = C[C.structure_2019 == ""].reset_index(drop=True)            # soil cells only
N = len(C); row = C.row.to_numpy(); col = C.col.to_numpy()
G = np.full((row.max() + 2, col.max() + 2), -1); G[row, col] = np.arange(N)
H = pd.read_csv(os.path.join(BASE, "07_场地污染全貌", "checks", "hole_groups.csv")).set_index("hole_id")
TPH_G = "Non-halogenated hydrocarbons"


def location(name):                       # a location is one hole or several holes at one point, joined by ";"
    h = H.loc[name.split(";")]
    return dict(cover=bool(h[COVER_G].any().any()), pah=bool(h[SHED_G].any()), tph=bool(h[TPH_G].any()),
                bap=float(h["benzo(a)pyrene max mg/kg"].max()))


LOC = {n: location(n) for n in sorted(set(C.nearest_location) | set(C.holes[C.holes != ""]))}
measured = (C.source == "measured").to_numpy()
M = pd.DataFrame([LOC[n] for n in C.holes[measured]], index=C.index[measured])
zone = C.zone.to_numpy()
Z = M.join(C.zone).groupby("zone").agg(locations=("cover", "size"), cover=("cover", "sum"), pah=("pah", "sum"), tph=("tph", "sum"))
Z["share_cover"] = (Z.cover / Z.locations).round(3)
Z["soil_cells"] = C.groupby("zone").size()
Z["unsampled_cells"] = Z.soil_cells - Z.locations
Z["cover_cells_by_share"] = (Z.cover + Z.share_cover * Z.unsampled_cells).round(0)
Z["cover_m3_by_share"] = (Z.cover_cells_by_share * VOL).round(0)
Z.to_csv(os.path.join(ROOT, "checks", "zone_need_shares.csv"))
say("\n== locations by zone =="); say(Z.to_string())
say("cover soil by zone shares: %.0f cells, %.0f m3; every soil cell: %d cells, %.0f m3" % (
    Z.cover_cells_by_share.sum(), Z.cover_m3_by_share.sum(), N, N * VOL))

NEED, BAP, TPHF = {}, {}, {}
for name in ("main", "nearest"):
    cover = np.zeros(N, bool); pah = np.zeros(N, bool); tph = np.zeros(N, bool); bap = np.full(N, np.nan)
    for i in range(N):
        if measured[i]:
            v = LOC[C.holes[i]]
        elif name == "nearest":
            v = LOC[C.nearest_location[i]]
        else:                             # majority of the zone's locations; no concentration is assigned
            z = Z.loc[zone[i]]
            v = dict(cover=z.cover * 2 >= z.locations, pah=z.pah * 2 >= z.locations, tph=z.tph * 2 >= z.locations, bap=np.nan)
        cover[i], pah[i], tph[i], bap[i] = v["cover"], v["pah"], v["tph"], v["bap"]
    need = np.where(cover, "cover", np.where(pah, "shed", "plant"))
    NEED[name], BAP[name], TPHF[name] = need, bap, tph
    C["need_" + name] = need; C["pah_" + name] = pah.astype(int); C["tph_" + name] = tph.astype(int)
    say("\nyear 0, %s map: cover %d cells (%.2f ha); shed %d; plant %d (of which petroleum hydrocarbons at the waste line, left in place: %d); "
        "cover cells that also have a PAH finding: %d" % (name, (need == "cover").sum(), (need == "cover").sum() * AREA / 1e4, (need == "shed").sum(),
                                                          (need == "plant").sum(), int((tph & (need == "plant")).sum()), int((cover & pah).sum())))
C[["cell_id", "row", "col", "easting", "northing", "zone", "source", "holes", "nearest_location", "need_main", "pah_main", "tph_main",
   "need_nearest", "pah_nearest", "tph_nearest"]].to_csv(os.path.join(ROOT, "data", "year0_needs.csv"), index=False)


def shed_years(c0, k):                    # whole years of first-order decay from c0 down to the target, at least 1
    return max(1, math.ceil(math.log(c0 / TARGET) / k))


S = []
for n, v in LOC.items():
    if v["pah"]:
        S.append(dict(location=n, bap_max=v["bap"], also_cover_group=v["cover"], also_tph=v["tph"],
                      years_slow=shed_years(v["bap"], RATE["slow"]), years_fast=shed_years(v["bap"], RATE["fast"])))
S = pd.DataFrame(S); S.to_csv(os.path.join(ROOT, "checks", "shed_years_by_location.csv"), index=False)
say("\n== locations with a PAH finding =="); say(S.to_string(index=False))

# ---------------------------------------------------------------- run
r = int(round(WORKS / CELL)); yy, xx = np.ogrid[-r:r + 1, -r:r + 1]; DISK = (yy * yy + xx * xx) <= r * r


def grid(mask):
    g = np.zeros(G.shape, bool); g[row[mask], col[mask]] = True
    return g


def run(mapname, scenario, supply, rate):
    need = NEED[mapname]
    finish = np.zeros(N, int)                                    # year in which a cell is finished; 0 = not yet
    method = np.full(N, "cover", dtype=object)
    if scenario == "design":
        plant = need == "plant"; shed = need == "shed"
        method[plant] = "plant"; method[shed] = "shed"
        finish[plant] = PLANT_Y
        for i in np.where(shed)[0]:
            finish[i] = shed_years(BAP[mapname][i], RATE[rate]) + PLANT_Y
    todo = method == "cover"
    per_year = N if supply == "all" else int(float(supply) // VOL)
    assert per_year >= 1
    out, t = [], 0
    while (finish == 0).any() or t < finish.max():
        t += 1
        assert t <= YMAX
        before = (finish > 0) & (finish < t)                     # finished by the end of the previous year
        pending = np.where(todo & (finish == 0))[0]
        now = np.zeros(N, bool)
        if len(pending):
            if before.any():
                d = ndi.distance_transform_edt(~grid(before))[row[pending], col[pending]]
            else:
                d = np.zeros(len(pending))
            order = pending[np.lexsort((col[pending], -row[pending], d))]
            now[order[:per_year]] = True
            finish[now] = t
        buffer = ndi.binary_dilation(grid(now), structure=DISK)[row, col] if now.any() else np.zeros(N, bool)
        done = (finish > 0) & (finish <= t)
        out.append(dict(map=mapname, scenario=scenario, supply=supply, rate=rate, year=t, covered_this_year=int(now.sum()),
                        cover_m3_cumulative=round(float((todo & done).sum() * VOL), 1), sheds_in_use=int(((method == "shed") & (finish - PLANT_Y >= t)).sum()),
                        finished_cells=int(done.sum()), finished_ha=round(done.sum() * AREA / 1e4, 3),
                        usable_during_year_ha=round((before & ~buffer).sum() * AREA / 1e4, 3)))
    return pd.DataFrame(out), finish, method


runs = [("main", "baseline", s, "-") for s in SUPPLY]            # the baseline does not depend on the map or the rate
for m in ("main", "nearest"):
    for s in SUPPLY:
        runs.append((m, "design", s, "slow"))
    runs.append((m, "design", "all", "fast"))
Y, R, CELLS = [], [], []
say("\n== runs ==")
for m, sc, s, rt in runs:
    y, finish, method = run(m, sc, s, rt)
    Y.append(y)
    g = lambda yr, c: float(y[c][y.year == min(yr, y.year.max())].iloc[0])
    rec = dict(map="-" if sc == "baseline" else m, scenario=sc, supply_m3_per_year=s, rate=rt, cover_cells=int((method == "cover").sum()),
               cover_m3=round(float((method == "cover").sum() * VOL), 1), shed_cells=int((method == "shed").sum()),
               shed_years_total=int((finish[method == "shed"] - PLANT_Y).sum()), plant_cells=int((method == "plant").sum()),
               finished_year=int(finish.max()), finished_ha_year1=g(1, "finished_ha"), finished_ha_year2=g(2, "finished_ha"),
               finished_ha_year5=g(5, "finished_ha"), finished_ha_year10=g(10, "finished_ha"))
    R.append(rec)
    say("%-8s %-8s supply %-6s rate %-4s cover %4d cells %8.0f m3  shed %3d cells %3d shed-years  plant %4d  finished: year %d; ha at end of year 1: %.2f" % (
        rec["map"], sc, s, rt, rec["cover_cells"], rec["cover_m3"], rec["shed_cells"], rec["shed_years_total"], rec["plant_cells"], rec["finished_year"], rec["finished_ha_year1"]))
    if s in ("10000", "all") and rt != "fast":
        CELLS.append(pd.DataFrame(dict(map=rec["map"], scenario=sc, supply=s, cell_id=C.cell_id, row=row, col=col, method=method, finished_year=finish)))
Y = pd.concat(Y); Y.loc[Y.scenario == "baseline", "map"] = "-"
Y.to_csv(os.path.join(ROOT, "data", "yearly.csv"), index=False)
pd.DataFrame(R).to_csv(os.path.join(ROOT, "checks", "run_summary.csv"), index=False)
pd.concat(CELLS).to_csv(os.path.join(ROOT, "data", "run_cells.csv"), index=False)
say("\nsoil cells: %d; area %.2f ha; runs: %d" % (N, N * AREA / 1e4, len(runs)))
LOG.close()
