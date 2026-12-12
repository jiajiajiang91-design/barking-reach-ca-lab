"""Steps 4 and 5: train and test on held-out locations across depth horizons (`all_depths`, `shallow_0_1m`, `deep_gt_1m`).

For each of 20 splits (3 x 5 random folds, 5 folds of 100 m blocks) every method predicts the 8 outcomes at the held-out
test locations, which it has never seen:
  site         no spatial information: whole-site median / proportion of the training locations
  zone         preset rule 1: median / proportion of the training locations of the zone
  zone_infill  two-variable discrete lookup: (zone x infilled_land) statistic of training locations
  voronoi_1nn  legacy preset rule: 1-NN Voronoi copying within zone (0 archival layers)
  rule_ca      fair preset rule 2: archival source-hazard prior (specified in this study) + within-zone 8-neighbour diffusion CA (0 trained weights)
  rf           random forest on the layer values of the cell (no neighbours)
  nca          trained RD-NCA: layers + measured values at the training locations + 8-neighbour reaction-diffusion
  nca_layers   the same RD-NCA given the layers only
  nca_seeds    the same RD-NCA given the measured values only

Strict zero-leakage standardization: during RD-NCA training with validation early stopping, `Scaler` is fitted strictly on
`fit` locations (not even `val` statistics enter `Scaler`), and `val` is used solely to select `best_iteration`.
Output: data/cv_predictions.csv (all_depths), data/cv_predictions_horizons.csv (all 3 horizons),
        data/cv_curves.csv, data/cv_fits.csv, data/models/*.npz, data/learning_snapshots.npz, checks/03_cv_log.txt
"""
import os
import sys
import time
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import (Site, Scaler, CFG, DATA, MODELS, TARGETS, NT, NC, HORIZONS, Log, train_nca, predict_nca, save_model,
                      predict_site, predict_zone, predict_zone_infill, predict_voronoi_1nn, predict_rule_ca, write_csv)

VARIANTS = {"nca": (True, True), "nca_layers": (True, False), "nca_seeds": (False, True)}
DEMO = ("all_depths", "random", 1, 1, "nca", 1)
SNAP_AT = (0, 10, 30, 80, 200)
_sites = {}


def get_site(horizon):
    if horizon not in _sites:
        _sites[horizon] = Site(horizon)
    return _sites[horizon]


def fit_one(task):
    horizon, scheme, rep, fold, variant, init, fit, val, test = task
    s = get_site(horizon)
    use_layers, use_seeds = VARIANTS[variant]
    train = np.sort(np.concatenate([fit, val]))
    # Fit Scaler strictly on `fit` so `val` distribution never leaks into standardization before early stopping
    sc = Scaler(s.Y, fit)
    Yz = sc.z(s.Y)
    demo = (horizon, scheme, rep, fold, variant, init) == DEMO
    t = time.time()
    key = (scheme, rep, fold, variant, init) if horizon == "all_depths" else (horizon, scheme, rep, fold, variant, init)
    model, curve, best_iter, snaps = train_nca(
        s, Yz, fit, val, key, use_layers=use_layers, use_seeds=use_seeds,
        extra=test, snapshots=set(SNAP_AT) if demo else None, scaler=sc
    )
    if horizon == "all_depths":
        save_model(model, sc, os.path.join(MODELS, "%s_r%d_f%d_%s_i%d.npz" % (scheme, rep, fold, variant, init)))
    else:
        save_model(model, sc, os.path.join(MODELS, "%s_%s_r%d_f%d_%s_i%d.npz" % (horizon, scheme, rep, fold, variant, init)))
    pred = predict_nca(s, model, Yz, train, sc, use_layers, use_seeds)
    if demo:
        snaps["best"] = predict_nca(s, model, Yz, fit, sc, use_layers, use_seeds)
        for st_it in SNAP_AT:
            if st_it not in snaps:
                snaps[st_it] = snaps["best"]
        np.savez_compressed(os.path.join(DATA, "learning_snapshots.npz"), fit=fit, val=val, test=test, best_iter=best_iter,
                            **{"iter_%s" % k: v.astype(np.float32) for k, v in snaps.items()})
    curve.insert(0, "init", init)
    curve.insert(0, "variant", variant)
    curve.insert(0, "horizon", horizon)
    vloss_rows = curve.loc[curve.iteration == best_iter, "loss_val"]
    vloss = float(vloss_rows.iloc[0]) if len(vloss_rows) else np.nan
    return dict(key=(horizon, scheme, rep, fold, variant, init), pred=pred[s.loc_rows[test]], curve=curve,
                best_iter=best_iter, val_loss=vloss, seconds=time.time() - t)


def main():
    from multiprocessing import Pool
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    say = Log("03_cv_log.txt")
    s0 = get_site("all_depths")
    splits = s0.splits()
    tasks = [
        (h, sp["scheme"], sp["repeat"], sp["fold"], v, i, sp["fit"], sp["val"], sp["test"])
        for h in HORIZONS for sp in splits for v in VARIANTS for i in range(1, CFG["n_init"] + 1)
    ]
    say("horizons:", HORIZONS, "; splits per horizon:", len(splits), "; total automaton fits:", len(tasks))
    t0 = time.time()
    n_workers = min(12, max(1, (os.cpu_count() or 4) - 2))
    with Pool(n_workers) as pool:
        res = pool.map(fit_one, tasks, chunksize=1)
    print("automaton fits done in %.0f s on %d workers" % (time.time() - t0, n_workers), flush=True)
    by = {r["key"]: r for r in res}

    all_rows, curves, fits = [], [], []
    for h in HORIZONS:
        s = get_site(h)
        for sp in splits:
            key3 = (sp["scheme"], sp["repeat"], sp["fold"])
            train, test = np.sort(np.concatenate([sp["fit"], sp["val"]])), sp["test"]
            preds = {
                "site": predict_site(s, train)[s.loc_rows[test]],
                "zone": predict_zone(s, train)[s.loc_rows[test]],
                "zone_infill": predict_zone_infill(s, train)[s.loc_rows[test]],
                "voronoi_1nn": predict_voronoi_1nn(s, train)[s.loc_rows[test]],
                "rule_ca": predict_rule_ca(s, train)[s.loc_rows[test]],
            }
            Xte = s.X[s.loc_rows[test]]
            rf = np.zeros((len(test), NT))
            for j in range(NT):
                tr_j = train[np.isfinite(s.Y[train, j])]
                Xtr_j = s.X[s.loc_rows[tr_j]]
                yv = s.Y[tr_j, j]
                seed = 20261208 + 1000 * sp["repeat"] + 10 * sp["fold"] + j + (500 if sp["scheme"] == "block" else 0)
                if j < NC:
                    rf[:, j] = RandomForestRegressor(CFG["rf_trees"], min_samples_leaf=CFG["rf_min_leaf"], random_state=seed, n_jobs=1).fit(Xtr_j, yv).predict(Xte)
                elif len(np.unique(yv)) < 2:
                    rf[:, j] = yv[0]
                else:
                    rf[:, j] = RandomForestClassifier(CFG["rf_trees"], min_samples_leaf=CFG["rf_min_leaf"], random_state=seed, n_jobs=1).fit(Xtr_j, yv).predict_proba(Xte)[:, 1]
            preds["rf"] = rf

            for v in VARIANTS:
                rr = [by[(h,) + key3 + (v, i)] for i in range(1, CFG["n_init"] + 1)]
                preds[v] = np.mean([r["pred"] for r in rr], axis=0)
                for r in rr:
                    c = r["curve"].copy()
                    for name, val in zip(("fold", "repeat", "scheme"), key3[::-1]):
                        c.insert(1, name, val)
                    if h == "all_depths":
                        curves.append(c.drop(columns="horizon"))
                    fits.append(dict(horizon=h, scheme=key3[0], repeat=key3[1], fold=key3[2], variant=v, init=r["key"][5],
                                     best_iteration=r["best_iter"], loss_val_at_best=r["val_loss"],
                                     iterations_run=int(r["curve"].iteration.max()), seconds=round(r["seconds"], 1)))
            for m, p in preds.items():
                d = pd.DataFrame(p, columns=["pred_" + t for t in TARGETS])
                d.insert(0, "method", m)
                d.insert(0, "cell_id", s.loc.cell_id.to_numpy()[test])
                for name, val in zip(("fold", "repeat", "scheme"), key3[::-1]):
                    d.insert(0, name, val)
                d.insert(0, "horizon", h)
                all_rows.append(d)

    PH = pd.concat(all_rows, ignore_index=True)
    assert PH[["pred_" + t for t in TARGETS]].notna().all().all()
    write_csv(PH, "cv_predictions_horizons.csv")

    P_main = PH[PH.horizon == "all_depths"].drop(columns="horizon").reset_index(drop=True)
    write_csv(P_main, "cv_predictions.csv")
    write_csv(pd.concat(curves, ignore_index=True), "cv_curves.csv")

    FH = pd.DataFrame(fits)
    write_csv(FH.drop(columns="seconds"), "cv_fits_horizons.csv")
    F_main = FH[FH.horizon == "all_depths"].drop(columns=["horizon", "seconds"]).reset_index(drop=True)
    write_csv(F_main, "cv_fits.csv")

    for h in HORIZONS:
        say("\niteration kept (lowest validation loss), horizon = %s:" % h)
        for v, d in FH[FH.horizon == h].groupby("variant"):
            say("   %-11s median %d, range %d-%d ; fits that ran to max_iter (%d): %d of %d" % (
                v, d.best_iteration.median(), d.best_iteration.min(), d.best_iteration.max(),
                CFG["max_iter"], (d.iterations_run == CFG["max_iter"]).sum(), len(d)))
    print("seconds per fit: median %.1f" % FH.seconds.median(), flush=True)
    say("rows written (all_depths):", len(P_main), "; rows written (all horizons):", len(PH))


if __name__ == "__main__":
    main()
