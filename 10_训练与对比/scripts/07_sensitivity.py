"""How much the held-out result depends on the RD-NCA and Random Forest hyperparameter settings.

The main run (script 03) uses the settings of mlcommon.CFG. Here each setting is changed one at a time and the 15 random
splits are run again with strict `fit`-only standardization.
Output: checks/07_sensitivity.csv, checks/07_sensitivity_log.txt
"""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import Site, Scaler, CFG, CHECKS, TARGETS, NC, SCORE_ROWS, Log, train_nca, predict_nca, predict_site, scores, write_csv

ALT = [
    ("main run", {}),
    ("learning rate 0.001 (main 0.003)", dict(lr=1e-3)),
    ("hidden units 8 (main 12)", dict(hidden=8)),
    ("steps 8 (main 16)", dict(steps=8)),
    ("steps 32 (main 16)", dict(steps=32)),
    ("weight decay 0.01 (main 0.002)", dict(weight_decay=1e-2)),
    ("hidden share 0.5 (main 0.3)", dict(hide_frac=0.5)),
]
RF_ALT = [("random forest, main run (leaf 5)", 5), ("random forest, leaf 1", 1), ("random forest, leaf 10", 10)]
_site = None


def site():
    global _site
    if _site is None:
        _site = Site("all_depths")
    return _site


def one(task):
    name, change, rep, fold, init, fit, val, test = task
    s = site()
    cfg = dict(CFG, **change)
    train = np.sort(np.concatenate([fit, val]))
    sc = Scaler(s.Y, fit)
    Yz = sc.z(s.Y)
    model, _, best_iter, _ = train_nca(s, Yz, fit, val, ("random", rep, fold, "nca", init), cfg=cfg, scaler=sc)
    return name, rep, fold, predict_nca(s, model, Yz, train, sc)[s.loc_rows[test]], best_iter


def main():
    from multiprocessing import Pool
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    say = Log("07_sensitivity_log.txt")
    s = site()
    splits = [x for x in s.splits() if x["scheme"] == "random"]
    tasks = [(n, c, sp["repeat"], sp["fold"], i, sp["fit"], sp["val"], sp["test"]) for n, c in ALT for sp in splits for i in range(1, CFG["n_init"] + 1)]
    with Pool(min(12, max(1, (os.cpu_count() or 4) - 2))) as pool:
        res = pool.map(one, tasks, chunksize=1)
    rows = []
    for sp in splits:
        train, test = np.sort(np.concatenate([sp["fit"], sp["val"]])), sp["test"]
        ref = scores(predict_site(s, train)[s.loc_rows[test]], s.Y[test])
        for n, _ in ALT:
            rr = [r for r in res if r[0] == n and r[1] == sp["repeat"] and r[2] == sp["fold"]]
            sc_ = scores(np.mean([r[3] for r in rr], 0), s.Y[test])
            rows.append(dict(setting=n, model="neural CA", repeat=sp["repeat"], fold=sp["fold"],
                             kept_iteration_mean_of_split_medians=float(np.median([r[4] for r in rr])),
                             **{k: 1 - sc_[k] / ref[k] for k in SCORE_ROWS}))
        for n, leaf in RF_ALT:
            p = np.zeros((len(test), len(TARGETS)))
            for j in range(len(TARGETS)):
                M = RandomForestRegressor if j < NC else RandomForestClassifier
                m = M(CFG["rf_trees"], min_samples_leaf=leaf, random_state=20261208 + 1000 * sp["repeat"] + 10 * sp["fold"] + j, n_jobs=1).fit(s.X[s.loc_rows[train]], s.Y[train, j])
                p[:, j] = m.predict(s.X[s.loc_rows[test]]) if j < NC else m.predict_proba(s.X[s.loc_rows[test]])[:, 1]
            sc_ = scores(p, s.Y[test])
            rows.append(dict(setting=n, model="random forest", repeat=sp["repeat"], fold=sp["fold"],
                             kept_iteration_mean_of_split_medians=np.nan, **{k: 1 - sc_[k] / ref[k] for k in SCORE_ROWS}))
    R = pd.DataFrame(rows)
    out = R.groupby(["model", "setting"], sort=False)[["kept_iteration_mean_of_split_medians"] + SCORE_ROWS].mean().reset_index()
    write_csv(out, "07_sensitivity.csv", CHECKS)
    say("mean skill against the whole-site value over the 15 random splits, one setting changed at a time:")
    say(out.to_string(index=False, float_format=lambda v: "%.2f" % v))


if __name__ == "__main__":
    main()
