"""Does the trained RD-NCA benefit from 8-neighbour spatial exchange?

Direct zero-flux ablation test:
  - Main run: cell updates use exact zero-row-sum graph Laplacian L = A - I and Sobel directional differences Gx, Gy.
  - Neighbour exchange switched off: L = 0, Gx = 0, Gy = 0 (zero inter-cell flux, zero artificial state decay).
Evaluated on both the 15 random splits (`checks/08_no_neighbour.csv`) and the 5 100 m spatial block splits
(`checks/08_no_neighbour_block.csv`).
"""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import Site, Scaler, CFG, CHECKS, SCORE_ROWS, Log, train_nca, predict_nca, predict_site, scores, write_csv

SETTINGS = [("main run: with neighbour exchange", True), ("neighbour exchange switched off", False)]
_site = None


def site():
    global _site
    if _site is None:
        _site = Site("all_depths")
    return _site


def one(task):
    scheme, name, exchange, rep, fold, init, fit, val, test = task
    s = site()
    train = np.sort(np.concatenate([fit, val]))
    sc = Scaler(s.Y, fit)
    Yz = sc.z(s.Y)
    model, _, best_iter, _ = train_nca(s, Yz, fit, val, (scheme, rep, fold, "nca", init), scaler=sc, exchange=exchange)
    pred = predict_nca(s, model, Yz, train, sc, exchange=exchange)[s.loc_rows[test]]
    return scheme, name, rep, fold, pred, best_iter


def summarise_scheme(s, splits, res, scheme):
    rows = []
    for sp in splits:
        train, test = np.sort(np.concatenate([sp["fit"], sp["val"]])), sp["test"]
        ref = scores(predict_site(s, train)[s.loc_rows[test]], s.Y[test])
        for n, _ in SETTINGS:
            rr = [r for r in res if r[0] == scheme and r[1] == n and r[2] == sp["repeat"] and r[3] == sp["fold"]]
            sc_ = scores(np.mean([r[4] for r in rr], 0), s.Y[test])
            rows.append(dict(setting=n, repeat=sp["repeat"], fold=sp["fold"], **{k: 1 - sc_[k] / ref[k] for k in SCORE_ROWS}))
    R = pd.DataFrame(rows)
    out = R.groupby("setting", sort=False)[SCORE_ROWS].mean().reset_index()
    out.insert(1, "row", "mean error reduction over %d splits" % len(splits))
    a, b = (R[R.setting == n].sort_values(["repeat", "fold"])[SCORE_ROWS].to_numpy() for n, _ in SETTINGS)
    wins = pd.DataFrame([dict(setting="main run lower error than switched off", row="number of splits out of %d" % len(splits),
                              **dict(zip(SCORE_ROWS, (a > b).sum(0))))])
    return pd.concat([out, wins], ignore_index=True)


def main():
    from multiprocessing import Pool
    say = Log("08_no_neighbour_log.txt")
    s = site()
    all_splits = s.splits()
    tasks = [
        (sp["scheme"], n, e, sp["repeat"], sp["fold"], i, sp["fit"], sp["val"], sp["test"])
        for sp in all_splits for n, e in SETTINGS for i in range(1, CFG["n_init"] + 1)
    ]
    with Pool(min(12, max(1, (os.cpu_count() or 4) - 2))) as pool:
        res = pool.map(one, tasks, chunksize=1)

    for scheme, fname in (("random", "08_no_neighbour.csv"), ("block", "08_no_neighbour_block.csv")):
        sp_sub = [x for x in all_splits if x["scheme"] == scheme]
        out = summarise_scheme(s, sp_sub, res, scheme)
        write_csv(out, fname, CHECKS)
        say("\nerror reduction against the baseline at the test locations (%s, %d splits):" % (scheme, len(sp_sub)))
        say(out.to_string(index=False, float_format=lambda v: "%.3f" % v))


if __name__ == "__main__":
    main()
