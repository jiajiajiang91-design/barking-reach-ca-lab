"""Which layers the trained models use: permutation at the held-out locations, plus seed-removal propagation test.

For every random split and every layer, the layer's channels are shuffled between cells (5 shuffles) and the test locations are
predicted again with the fitted model. Importance = score with the layer shuffled - score with the layer intact.
Also tests whether the trained RD-NCA (layers + samples) genuinely propagates measured borehole values across neighbours by
removing the seed values at prediction time (`05_samples_removed.csv`).
Output: checks/05_importance.csv, checks/05_samples_removed.csv, checks/05_importance_log.txt
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import Site, CFG, DATA, CHECKS, MODELS, TARGETS, NC, SCORE_ROWS, Log, rng_for, load_model, predict_nca, scores, write_csv
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier

say = Log("05_importance_log.txt")
s = Site("all_depths")
ch = pd.read_csv(os.path.join(DATA, "input_channels.csv"))
ch = ch[ch.included == 1].reset_index(drop=True)
layers = list(dict.fromkeys(ch.layer))
cols_of = {l: np.where(ch.layer.to_numpy() == l)[0] for l in layers}
K = 5
perms = {(l, k): rng_for("perm", l, k).permutation(s.n) for l in layers for k in range(K)}
n_x = s.X.shape[1]
rows, removed = [], []
for sp in [x for x in s.splits() if x["scheme"] == "random"]:
    train, test = np.sort(np.concatenate([sp["fit"], sp["val"]])), sp["test"]
    tr_rows, te_rows = s.loc_rows[train], s.loc_rows[test]
    truth = s.Y[test]
    rfs = []
    for j in range(len(TARGETS)):
        seed = 20261208 + 1000 * sp["repeat"] + 10 * sp["fold"] + j
        M = RandomForestRegressor if j < NC else RandomForestClassifier
        rfs.append(M(CFG["rf_trees"], min_samples_leaf=CFG["rf_min_leaf"], random_state=seed, n_jobs=1).fit(s.X[tr_rows], s.Y[train, j]))
    nets = {
        v: [load_model(os.path.join(MODELS, "random_r%d_f%d_%s_i%d.npz" % (sp["repeat"], sp["fold"], v, i)), n_x)
            for i in range(1, CFG["n_init"] + 1)]
        for v in ("nca", "nca_layers")
    }

    def predict(method, X):
        if method == "rf":
            return np.column_stack([m.predict(X[te_rows]) if j < NC else m.predict_proba(X[te_rows])[:, 1] for j, m in enumerate(rfs)])
        return np.mean([predict_nca(s, m, sc.z(s.Y), train, sc, True, method == "nca", X=X)[te_rows] for m, sc in nets[method]], 0)

    full = np.mean([predict_nca(s, m, sc.z(s.Y), train, sc, True, True)[te_rows] for m, sc in nets["nca"]], 0)
    bare = np.mean([predict_nca(s, m, sc.z(s.Y), train, sc, True, False)[te_rows] for m, sc in nets["nca"]], 0)
    sa, sb = scores(full, truth), scores(bare, truth)
    removed.append(dict(repeat=sp["repeat"], fold=sp["fold"],
                        largest_change_log10=float(np.abs(full[:, :NC] - bare[:, :NC]).max()),
                        largest_change_probability=float(np.abs(full[:, NC:] - bare[:, NC:]).max()),
                        **{"score_change_" + k: sb[k] - sa[k] for k in SCORE_ROWS}))
    for method in ("nca", "nca_layers", "rf"):
        base = scores(predict(method, s.X), truth)
        for l in layers:
            acc = {k: 0.0 for k in SCORE_ROWS}
            for k in range(K):
                X = s.X.copy()
                X[:, cols_of[l]] = s.X[perms[(l, k)]][:, cols_of[l]]
                sc_ = scores(predict(method, X), truth)
                for o in SCORE_ROWS:
                    acc[o] += (sc_[o] - base[o]) / K
            rows.append(dict(repeat=sp["repeat"], fold=sp["fold"], method=method, layer=l, **acc))
    say("split repeat %d fold %d done" % (sp["repeat"], sp["fold"]))

R = pd.DataFrame(rows)
out = R.groupby(["method", "layer"], sort=False)[SCORE_ROWS].mean().reset_index()
wins = R.groupby(["method", "layer"], sort=False)[SCORE_ROWS].agg(lambda x: int((x > 0).sum())).reset_index()
out = out.merge(wins, on=["method", "layer"], suffixes=("", "_splits_positive"))
out.insert(2, "label", out.layer.map(dict(zip(ch.layer, ch.label))))
write_csv(out, "05_importance.csv", CHECKS)
for m in ("nca", "nca_layers", "rf"):
    say("\n%s: increase in score when a layer is shuffled (mean of 15 splits; splits with an increase)" % m)
    t = out[out.method == m].sort_values("level", ascending=False)
    for _, r in t.iterrows():
        say("  %-38s" % r.label + "  ".join("%s %+.3f (%d)" % (k, r[k], r[k + "_splits_positive"]) for k in SCORE_ROWS))
Q = pd.DataFrame(removed)
write_csv(Q, "05_samples_removed.csv", CHECKS)
say("\ntrained RD-NCA (layers + samples) with no sampled values shown at prediction, 15 random splits: median max change %.4f log10, "
    "largest change %.4f log10 (concentrations), %.4f (probabilities); largest change of a score %.4f" % (
        Q.largest_change_log10.median(), Q.largest_change_log10.max(), Q.largest_change_probability.max(),
        Q[["score_change_" + k for k in SCORE_ROWS]].abs().to_numpy().max()))

# ---- Full-model reliance diagnostics: test-time removal of seeds/neighbours, distance decay, and learned gate values
import scipy.sparse as sp_mat
from mlcommon import predict_site, sigmoid
s_zero = Site("all_depths")
Z0 = sp_mat.csr_matrix((s.n, s.n), dtype=np.float32)
s_zero.L = s_zero.Gx = s_zero.Gy = Z0
r6 = lambda a: np.array([[float("%.6g" % x) if np.isfinite(x) else np.nan for x in row] for row in a])

sk_modes = {k: [] for k in ("full", "no_seeds", "no_neighbours", "layers_local_only")}
adiffs, akeeps = [], []
for sp_i in [x for x in s.splits() if x["scheme"] == "random"]:
    train, test = np.sort(np.concatenate([sp_i["fit"], sp_i["val"]])), sp_i["test"]
    te_rows = s.loc_rows[test]
    sc0 = scores(r6(predict_site(s, train)[te_rows]), s.Y[test])["level"]
    nets_i = [load_model(os.path.join(MODELS, "random_r%d_f%d_nca_i%d.npz" % (sp_i["repeat"], sp_i["fold"], i)), n_x) for i in range(1, CFG["n_init"] + 1)]
    for mod, _ in nets_i:
        adiffs.append(sigmoid(mod.p["a_diff"]))
        akeeps.append(sigmoid(mod.p["a_keep"]))
    pf = np.mean([predict_nca(s, m, sc.z(s.Y), train, sc, True, True)[te_rows] for m, sc in nets_i], 0)
    pns = np.mean([predict_nca(s, m, sc.z(s.Y), train, sc, True, False)[te_rows] for m, sc in nets_i], 0)
    pnn = np.mean([predict_nca(s_zero, m, sc.z(s.Y), train, sc, True, True)[te_rows] for m, sc in nets_i], 0)
    plo = np.mean([predict_nca(s_zero, m, sc.z(s.Y), train, sc, True, False)[te_rows] for m, sc in nets_i], 0)
    for k_m, arr in (("full", pf), ("no_seeds", pns), ("no_neighbours", pnn), ("layers_local_only", plo)):
        sk_modes[k_m].append(1.0 - scores(r6(arr), s.Y[test])["level"] / sc0)

allp = np.arange(len(s.loc))
fin_nets = [load_model(os.path.join(MODELS, "final_nca_i%d.npz" % i), n_x) for i in range(1, CFG["n_init_final"] + 1)]
pw = np.mean([predict_nca(s, m, sc.z(s.Y), allp, sc, True, True) for m, sc in fin_nets], 0)
pwo = np.mean([predict_nca(s, m, sc.z(s.Y), allp, sc, True, False) for m, sc in fin_nets], 0)
dp_lev = np.abs(pw - pwo)[:, TARGETS.index("lev_ge_medium")]
dist_h = pd.read_csv(os.path.join(s.cells_path if hasattr(s, "cells_path") else os.path.join(os.path.dirname(DATA), "..", "09_数据清洗与图层", "data", "layers_cells.csv"))).dist_mg_hole_m.to_numpy()
soil_m = s.cells.soil.to_numpy() == 1

rel_rows = [
    dict(metric="test_level_skill_full", value=round(float(np.mean(sk_modes["full"])), 4), note="full RD-NCA (layers + seeds + neighbours)"),
    dict(metric="test_level_skill_no_seeds", value=round(float(np.mean(sk_modes["no_seeds"])), 4), note="seeds omitted at test time"),
    dict(metric="test_level_skill_no_neighbours", value=round(float(np.mean(sk_modes["no_neighbours"])), 4), note="L=Gx=Gy=0 at test time"),
    dict(metric="test_level_skill_neither", value=round(float(np.mean(sk_modes["layers_local_only"])), 4), note="both seeds and neighbours omitted at test time"),
    dict(metric="alpha_diff_init", value=round(float(sigmoid(-0.5)), 4), note="initial channel diffusion gate"),
    dict(metric="alpha_diff_learned_mean", value=round(float(np.mean(adiffs)), 4), note="mean across 45 random CV fits and 8 channels"),
    dict(metric="gamma_keep_init", value=round(float(sigmoid(0.0)), 4), note="initial seed retention gate"),
    dict(metric="gamma_keep_learned_mean", value=round(float(np.mean(akeeps)), 4), note="mean across 45 random CV fits and 8 channels"),
]
for lo_d, hi_d in ((0, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 55)):
    bm = soil_m & (dist_h > lo_d) & (dist_h <= hi_d)
    rel_rows.append(dict(metric="seed_abs_dp_%d_%dm" % (lo_d, hi_d), value=round(float(dp_lev[bm].mean()), 4),
                         note="mean |dp(lev_ge_medium)| over %d soil cells at (%d,%d] m from nearest hole" % (int(bm.sum()), lo_d, hi_d)))
DF_REL = pd.DataFrame(rel_rows)
write_csv(DF_REL, "05_full_model_reliance.csv", CHECKS)
say("\nfull-model reliance diagnostics (`05_full_model_reliance.csv`):\n" + DF_REL.to_string(index=False))
