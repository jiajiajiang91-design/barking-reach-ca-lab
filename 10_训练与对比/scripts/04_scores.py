"""Scores of every method at the held-out locations, across `all_depths` and depth-unmixed horizons (`shallow_0_1m`, `deep_gt_1m`).

Scores (lower is better): concentrations: mean absolute error in log10 units; asbestos: Brier score; level: ranked probability
score (Brier of 'medium or high' + Brier of 'high'). Skill = 1 - score / score of the whole-site value.
Output: checks/04_scores_by_split.csv          one row per split x method x outcome (`all_depths`)
        checks/04_scores_summary.csv           summary over splits (`all_depths`)
        checks/04_horizon_scores_summary.csv   summary across `all_depths`, `shallow_0_1m`, `deep_gt_1m` (random & block CV + pooled AUC)
        checks/04_pairs.csv                    trained RD-NCA and RF against each other method
        checks/04_rank_agreement.csv           Spearman correlation and AUC of held-out predictions, per split
        checks/04_scores_log.txt
"""
import os
import sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import Site, DATA, CHECKS, TARGETS, CONT, BIN, NC, METHODS, SCORE_ROWS, HORIZONS, Log, scores, write_csv

say = Log("04_scores_log.txt")
P = pd.read_csv(os.path.join(DATA, "cv_predictions.csv"))
T = pd.read_csv(os.path.join(DATA, "targets.csv")).set_index("cell_id")
truth_all = np.column_stack([np.log10(T[c]) for c in CONT] + [T[b] for b in BIN])
pos = pd.Series(np.arange(len(T)), index=T.index)
PC = ["pred_" + t for t in TARGETS]

rows = []
for (sc, rep, fold, m), d in P.groupby(["scheme", "repeat", "fold", "method"], sort=False):
    pr, tr = d[PC].to_numpy(), truth_all[pos[d.cell_id].to_numpy()]
    s = scores(pr, tr)
    for k in SCORE_ROWS:
        if k in CONT:
            idx_c = CONT.index(k)
            ok = np.isfinite(tr[:, idx_c]) & np.isfinite(pr[:, idx_c])
            rmse = float(np.sqrt(((pr[ok, idx_c] - tr[ok, idx_c]) ** 2).mean())) if ok.any() else np.nan
        else:
            rmse = np.nan
        rows.append(dict(scheme=sc, repeat=rep, fold=fold, method=m, outcome=k, n_test=len(d), score=s[k], rmse_log10=rmse))
S = pd.DataFrame(rows)
ref = S[S.method == "site"].set_index(["scheme", "repeat", "fold", "outcome"]).score
S["score_site"] = ref.reindex(pd.MultiIndex.from_frame(S[["scheme", "repeat", "fold", "outcome"]])).to_numpy()
S["skill"] = 1 - S.score / S.score_site
rref = S[S.method == "site"].set_index(["scheme", "repeat", "fold", "outcome"]).rmse_log10
S["rmse_site"] = rref.reindex(pd.MultiIndex.from_frame(S[["scheme", "repeat", "fold", "outcome"]])).to_numpy()
write_csv(S, "04_scores_by_split.csv", CHECKS)

summ = S.groupby(["scheme", "method", "outcome"], sort=False).agg(
    splits=("skill", "size"), score_mean=("score", "mean"), score_site_mean=("score_site", "mean"),
    rmse_log10_mean=("rmse_log10", "mean"), rmse_site_mean=("rmse_site", "mean"),
    skill_mean=("skill", "mean"), skill_min=("skill", "min"), skill_max=("skill", "max"),
    splits_better_than_site=("skill", lambda x: int((x > 0).sum()))
).reset_index()
summ["skill_pooled"] = 1 - summ.score_mean / summ.score_site_mean
summ["rmse_skill_pooled"] = 1 - summ.rmse_log10_mean / summ.rmse_site_mean
write_csv(summ, "04_scores_summary.csv", CHECKS)

pairs = []
for sc, d in S.groupby("scheme"):
    w = d.pivot_table(index=["repeat", "fold", "outcome"], columns="method", values="score")
    for a in ("nca", "rf"):
        for b in [m for m in METHODS if m != a and m in w.columns]:
            for k in SCORE_ROWS:
                diff = (w[a] - w[b]).xs(k, level="outcome")
                pairs.append(dict(scheme=sc, method=a, against=b, outcome=k, splits=len(diff), mean_difference_in_score=diff.mean(),
                                  splits_where_method_is_better=int((diff < 0).sum()), splits_where_other_is_better=int((diff > 0).sum())))
write_csv(pd.DataFrame(pairs), "04_pairs.csv", CHECKS)

rk = []
for (sc, rep, fold, m), d in P.groupby(["scheme", "repeat", "fold", "method"], sort=False):
    tr = truth_all[pos[d.cell_id].to_numpy()]
    pr = d[PC].to_numpy()
    for j, t in enumerate(TARGETS):
        ok = np.isfinite(tr[:, j]) & np.isfinite(pr[:, j])
        const = (ok.sum() < 2) or (np.ptp(pr[ok, j]) == 0) or (np.ptp(tr[ok, j]) == 0)
        rk.append(dict(scheme=sc, repeat=rep, fold=fold, method=m, outcome=t, n=int(ok.sum()), statistic="Spearman rho" if j < NC else "AUC",
                       value=np.nan if const else (spearmanr(pr[ok, j], tr[ok, j])[0] if j < NC else roc_auc_score(tr[ok, j], pr[ok, j]))))
    lev = tr[:, NC + 1] + tr[:, NC + 2]
    exp = pr[:, NC + 1] + pr[:, NC + 2]
    ok_l = np.isfinite(lev) & np.isfinite(exp)
    rk.append(dict(scheme=sc, repeat=rep, fold=fold, method=m, outcome="level", n=int(ok_l.sum()), statistic="Spearman rho",
                   value=np.nan if (ok_l.sum() < 2 or np.ptp(exp[ok_l]) == 0 or np.ptp(lev[ok_l]) == 0) else spearmanr(exp[ok_l], lev[ok_l])[0]))
R = pd.DataFrame(rk)
write_csv(R, "04_rank_agreement.csv", CHECKS)

for sc in ("random", "block"):
    say("\nskill against the whole-site value (`all_depths`), mean over the %s splits (lowest to highest):" % sc)
    t = summ[summ.scheme == sc]
    for m in [m for m in METHODS[1:] if m in set(t.method)]:
        say("  %-11s" % m + "  ".join("%s %+.2f (%+.2f to %+.2f)" % (k, *t[(t.method == m) & (t.outcome == k)][["skill_mean", "skill_min", "skill_max"]].iloc[0]) for k in SCORE_ROWS))
say("\nrank agreement within each split (`all_depths`, random splits, mean of 15): Spearman rho for concentrations and level, AUC for binary")
t = R[R.scheme == "random"].groupby(["method", "outcome"], sort=False).value.mean().unstack()
for m in [m for m in METHODS[1:] if m in t.index]:
    say("  %-11s" % m + "  ".join("%s %.2f" % (k, t.loc[m, k]) for k in SCORE_ROWS + ["lev_ge_medium"]))
say("\nhow often the trained RD-NCA scored better (`all_depths`, random splits, of 15):")
pp = pd.DataFrame(pairs)
for b in [m for m in METHODS if m != "nca" and m in set(pp.against)]:
    t = pp[(pp.scheme == "random") & (pp.method == "nca") & (pp.against == b)].set_index("outcome")
    say("  against %-11s" % b + "  ".join("%s %d" % (k, t.loc[k, "splits_where_method_is_better"]) for k in SCORE_ROWS))

# ---- Depth-unmixed horizon evaluation (`all_depths`, `shallow_0_1m`, `deep_gt_1m`) ----
ph_path = os.path.join(DATA, "cv_predictions_horizons.csv")
if os.path.exists(ph_path):
    PH = pd.read_csv(ph_path)
    h_rows = []
    jm, ja = TARGETS.index("lev_ge_medium"), TARGETS.index("asb_detected")
    for h in HORIZONS:
        sh = Site(h)
        pos_h = pd.Series(np.arange(len(sh.loc)), index=sh.loc.cell_id)
        dh = PH[PH.horizon == h]
        for sc in ("random", "block"):
            d_sc = dh[dh.scheme == sc]
            split_sc = {m: [] for m in METHODS if m in set(d_sc.method)}
            pooled_y = {m: [] for m in split_sc}
            pooled_p = {m: [] for m in split_sc}
            pooled_ya = {m: [] for m in split_sc}
            pooled_pa = {m: [] for m in split_sc}
            for (rep, fold, m), g in d_sc.groupby(["repeat", "fold", "method"], sort=False):
                if m not in split_sc:
                    continue
                pr = g[PC].to_numpy()
                tr = sh.Y[pos_h[g.cell_id].to_numpy()]
                split_sc[m].append(scores(pr, tr))
                ok_m = np.isfinite(tr[:, jm])
                pooled_y[m].append(tr[ok_m, jm])
                pooled_p[m].append(pr[ok_m, jm])
                ok_a = np.isfinite(tr[:, ja])
                pooled_ya[m].append(tr[ok_a, ja])
                pooled_pa[m].append(pr[ok_a, ja])
            ref_m = {k: float(np.nanmean([x[k] for x in split_sc["site"]])) for k in SCORE_ROWS}
            for m in split_sc:
                ym = np.concatenate(pooled_y[m])
                pm = np.concatenate(pooled_p[m])
                auc_need = float(roc_auc_score(ym, pm)) if len(np.unique(ym)) == 2 and np.ptp(pm) > 0 else np.nan
                ya = np.concatenate(pooled_ya[m])
                pa = np.concatenate(pooled_pa[m])
                auc_asb = float(roc_auc_score(ya, pa)) if len(np.unique(ya)) == 2 and np.ptp(pa) > 0 else np.nan
                rec = dict(horizon=h, scheme=sc, method=m, need_auc_pooled=round(auc_need, 4) if np.isfinite(auc_need) else np.nan,
                           asb_auc_pooled=round(auc_asb, 4) if np.isfinite(auc_asb) else np.nan)
                for k in SCORE_ROWS:
                    ms = float(np.nanmean([x[k] for x in split_sc[m]]))
                    rec["skill_pooled_" + k] = round(1.0 - ms / ref_m[k], 4) if ref_m[k] > 0 else np.nan
                h_rows.append(rec)
    HS = pd.DataFrame(h_rows)
    write_csv(HS, "04_horizon_scores_summary.csv", CHECKS)
    say("\n== Depth-horizon pooled skill and AUC across `all_depths`, `shallow_0_1m`, `deep_gt_1m` ==")
    for h in HORIZONS:
        for sc in ("random", "block"):
            sub = HS[(HS.horizon == h) & (HS.scheme == sc)]
            say("\n[%s | %s]" % (h, sc))
            for _, r in sub[sub.method != "site"].iterrows():
                say("  %-11s " % r.method + "  ".join("%s %+.2f" % (k, r["skill_pooled_" + k]) for k in SCORE_ROWS) +
                    "  | Need_AUC=%.3f  Asb_AUC=%.3f" % (r.need_auc_pooled, r.asb_auc_pooled))
