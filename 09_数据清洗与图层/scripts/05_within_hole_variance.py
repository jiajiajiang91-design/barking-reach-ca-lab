"""Step 2d. How much of the variation between Made Ground samples lies between holes, and how much inside one hole?

A map with one value per location can only describe the part that lies between holes. The part inside a hole (two or
more depths of the same hole) is out of reach of any such map, whatever model draws it.
Method: one-way random-effects analysis of variance on log10 concentration, holes as groups (unbalanced design, method
of moments). Only the 2020 investigation has more than one Made Ground sample per hole. Values below the detection limit
are kept at the limit, as in step 2. The within-hole part rests on the holes with two or more samples.
Input: data/samples_clean.csv    Output: checks/05_within_hole_variance.csv
Run: D:/anaconda3/python.exe -X utf8 -I scripts/05_within_hole_variance.py
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = pd.read_csv(os.path.join(HERE, "data", "samples_clean.csv"))
s = s[s.strata == "MG"]
rows = []
for v in ["As", "Pb", "CN", "BaP", "TPH"]:
    d = s[["hole_id", v]].dropna()
    y = np.log10(d[v])
    g = y.groupby(d.hole_id)
    k = g.size()
    n, a = len(d), len(k)
    ms_within = ((y - g.transform("mean")) ** 2).sum() / (n - a)
    ms_between = (k * (g.mean() - y.mean()) ** 2).sum() / (a - 1)
    n0 = (n - (k ** 2).sum() / n) / (a - 1)
    var_between = max((ms_between - ms_within) / n0, 0.0)
    rows.append(dict(variable=v, samples=n, holes=a, holes_with_two_or_more_samples=int((k >= 2).sum()),
                     variance_within_hole=round(ms_within, 3), variance_between_holes=round(var_between, 3),
                     share_between_holes=round(var_between / (var_between + ms_within), 2)))
out = pd.DataFrame(rows)
out.to_csv(os.path.join(HERE, "checks", "05_within_hole_variance.csv"), index=False, lineterminator="\n")
print(out.to_string(index=False))

# Also compute combined Phase 1 + Phase 2 within-hole vs between-hole ANOVA (139 holes, 47 multi-sample holes across 208 MG samples)
p2_path = os.path.join(HERE, "data", "phase2_samples_clean.csv")
if os.path.exists(p2_path):
    p2 = pd.read_csv(p2_path)
    p2 = p2[(p2.strata == "MG") & p2.cell_id.notna() & (p2.cell_id != "")]
    both_mg = pd.concat([s[["hole_id", "As", "Pb", "CN", "BaP", "TPH"]], p2[["hole_id", "As", "Pb", "CN", "BaP", "TPH"]]], ignore_index=True)
    rows_all = []
    for v in ["As", "Pb", "CN", "BaP", "TPH"]:
        d = both_mg[["hole_id", v]].dropna()
        y = np.log10(d[v])
        g = y.groupby(d.hole_id)
        k = g.size()
        n, a = len(d), len(k)
        ms_within = ((y - g.transform("mean")) ** 2).sum() / (n - a)
        ms_between = (k * (g.mean() - y.mean()) ** 2).sum() / (a - 1)
        n0 = (n - (k ** 2).sum() / n) / (a - 1)
        var_between = max((ms_between - ms_within) / n0, 0.0)
        rows_all.append(dict(variable=v, samples=n, holes=a, holes_with_two_or_more_samples=int((k >= 2).sum()),
                             variance_within_hole=round(ms_within, 3), variance_between_holes=round(var_between, 3),
                             share_between_holes=round(var_between / (var_between + ms_within), 2)))
    pd.DataFrame(rows_all).to_csv(os.path.join(HERE, "checks", "05_within_hole_variance_all_phases.csv"), index=False, lineterminator="\n")


def bh_adjust(pvals):
    pv = np.asarray(pvals, float)
    adj, run = np.empty(len(pv)), 1.0
    for rank, i in enumerate(np.argsort(pv)[::-1]):
        run = min(run, pv[i] * len(pv) / (len(pv) - rank))
        adj[i] = run
    return adj.round(4)

# Depth-unmixed within-zone spatial nearest-neighbour permutation test (5,000 shuffles inside zones, seed 20261208)
ch_path = os.path.join(HERE, "data", "cells_by_horizon.csv")
if os.path.exists(ch_path):
    ch = pd.read_csv(ch_path)
    zones = ["North", "Central", "Texaco", "Breach"]
    sim_rows = []
    for h_idx, hname in enumerate(("all_depths", "shallow_0_1m", "deep_gt_1m")):
        P = ch[ch.horizon == hname].reset_index(drop=True)
        xy = P[["easting", "northing"]].to_numpy(float)
        dist = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1])
        same = P.zone.to_numpy()[:, None] == P.zone.to_numpy()[None, :]
        iu = np.triu_indices(len(P), 1)
        zarr = P.zone.to_numpy()
        for n_key, key in enumerate(("As", "Pb", "BaP", "CN", "TPH")):
            rng = np.random.default_rng([20261208, 100 * h_idx + n_key])
            lv = np.log10(P[key].to_numpy(float))
            okv = np.isfinite(lv)
            dd = np.abs(lv[:, None] - lv[None, :])
            dmask = np.where(same & okv[:, None] & okv[None, :], dist, np.inf)
            np.fill_diagonal(dmask, np.inf)
            nn = dmask.argmin(1)
            has = np.isfinite(dmask.min(1))
            pairs = {tuple(sorted((i, int(nn[i])))) for i in np.where(has)[0]}
            pi = np.array(sorted(pairs))
            obs_med = float(np.median(dd[pi[:, 0], pi[:, 1]]))
            obs_mean = float(np.mean(dd[pi[:, 0], pi[:, 1]]))
            sz = same[iu] & okv[iu[0]] & okv[iu[1]]
            any_med = float(np.median(dd[iu][sz]))
            any_mean = float(np.mean(dd[iu][sz]))
            cnt_med, cnt_mean = 0, 0
            for _ in range(5000):
                p = lv.copy()
                for z in zones:
                    ix = np.where((zarr == z) & okv)[0]
                    if len(ix) > 1:
                        p[ix] = p[rng.permutation(ix)]
                diffs = np.abs(p[pi[:, 0]] - p[pi[:, 1]])
                if float(np.median(diffs)) <= obs_med + 1e-12:
                    cnt_med += 1
                if float(np.mean(diffs)) <= obs_mean + 1e-12:
                    cnt_mean += 1
            sim_rows.append(dict(
                horizon=hname, variable=key, n_locations=int(okv.sum()), n_nearest_pairs=len(pi),
                nearest_distance_median_m=round(float(np.median(dist[pi[:, 0], pi[:, 1]])), 1),
                nearest_same_zone_median_log10=round(obs_med, 3),
                any_same_zone_median_log10=round(any_med, 3),
                p_perm_median=round((cnt_med + 1) / 5001, 4),
                nearest_same_zone_mean_log10=round(obs_mean, 3),
                any_same_zone_mean_log10=round(any_mean, 3),
                p_perm_mean=round((cnt_mean + 1) / 5001, 4),
            ))
    sim_df = pd.DataFrame(sim_rows)
    sim_df["p_perm_median_bh5"] = np.nan
    sim_df["p_perm_mean_bh5"] = np.nan
    for hname in ("all_depths", "shallow_0_1m", "deep_gt_1m"):
        idx_h = sim_df.horizon == hname
        sim_df.loc[idx_h, "p_perm_median_bh5"] = bh_adjust(sim_df.loc[idx_h, "p_perm_median"])
        sim_df.loc[idx_h, "p_perm_mean_bh5"] = bh_adjust(sim_df.loc[idx_h, "p_perm_mean"])
    sim_df.to_csv(os.path.join(HERE, "checks", "05_horizon_spatial_similarity.csv"), index=False, lineterminator="\n")
    print("\n== Within-zone spatial similarity by depth horizon ==\n" + sim_df.to_string(index=False))
