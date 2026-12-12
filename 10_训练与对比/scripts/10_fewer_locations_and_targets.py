"""Two further checks on the main RD-NCA run: target focus (Part A) and sample-size degradation (Part B).

A. Target focus: compares training RD-NCA on all 8 outcomes simultaneously against training on level only (2 outcomes) or
   needs-treatment only (1 outcome). Verifies exact reproduction of `data/cv_predictions.csv` for "all 8 outcomes".
B. Fewer holes: subsamples 80, 60, 40, or 20 training locations outside the test fold and evaluates how gracefully each
   method degrades under sparse borehole coverage, using leak-free OOF threshold calibration for false-positive rates.
Output: checks/10_target_focus.csv, checks/10_fewer_locations.csv, checks/10_fewer_locations_and_targets_log.txt
"""
import os
import sys
import warnings
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlcommon
from mlcommon import (Site, Scaler, CFG, DATA, CHECKS, TARGETS, NT, NC, Log, rng_for, train_nca, predict_nca, predict_site, predict_zone,
                      predict_zone_infill, predict_voronoi_1nn, predict_rule_ca, sigmoid, write_csv)

ORIGINAL_LOSS = mlcommon.loss_and_grad
JM, JH = TARGETS.index("lev_ge_medium"), TARGETS.index("lev_high")
FOCUS = {"all 8 outcomes (main run)": None, "level only (2 outcomes)": [JM, JH], "needs treatment only (1 outcome)": [JM]}
SIZES = [80, 60, 40, 20]
RF_TARGETS = [0, JM, JH]
_site = None


def site():
    global _site
    if _site is None:
        _site = Site("all_depths")
    return _site


def masked_loss(keep):
    """mlcommon.loss_and_grad restricted to the yes-no outcomes in `keep` (respecting `logit_base`)."""
    cols = np.array(keep)
    b_cols = cols - NC

    def f(O, Yz, rows, idx, n_cells, cs, want_grad=True, logit_base=None, dtype=np.float32):
        if len(idx) == 0:
            return (np.nan, 0.0, np.nan, None) if not want_grad else (0.0, 0.0, 0.0, np.zeros((n_cells, cs), dtype))
        o = O[rows[idx]][:, cols].astype(np.float64)
        y = Yz[idx][:, cols]
        vb = np.isfinite(y)
        lb_off = np.zeros(len(cols), np.float64) if logit_base is None else np.asarray(logit_base, np.float64)[b_cols]
        pr = sigmoid(o + lb_off[None, :])
        yb = np.where(vb, y, 0.0)
        ce = -(yb * np.log(pr + 1e-12) + (1.0 - yb) * np.log(1.0 - pr + 1e-12))
        n_b = max(int(vb.sum()), 1)
        lb = float(np.where(vb, ce, 0.0).sum() / n_b) if vb.any() else 0.0
        if not want_grad:
            return lb, 0.0, lb, None
        G = np.zeros((n_cells, cs), dtype)
        G[np.ix_(rows[idx], cols)] = np.where(vb, (pr - yb) / n_b, 0.0).astype(dtype)
        return lb, 0.0, lb, G
    return f


def run(task):
    kind = task[0]
    s = site()
    if kind == "nca":
        _, label, keep, key, fit, val, train, test = task
        mlcommon.loss_and_grad = ORIGINAL_LOSS if keep is None else masked_loss(keep)
        sc = Scaler(s.Y, fit)
        Yz = sc.z(s.Y)
        model, _, best_iter, _ = train_nca(s, Yz, fit, val, key, scaler=sc)
        mlcommon.loss_and_grad = ORIGINAL_LOSS
        return label, key, predict_nca(s, model, Yz, train, sc)[s.loc_rows[test]], best_iter
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    _, label, key, train, test, seed = task
    Xtr, Xte = s.X[s.loc_rows[train]], s.X[s.loc_rows[test]]
    out = np.full((len(test), NT), np.nan)
    for j in RF_TARGETS:
        y = s.Y[train, j]
        if j < NC:
            out[:, j] = RandomForestRegressor(CFG["rf_trees"], min_samples_leaf=CFG["rf_min_leaf"], random_state=seed + j, n_jobs=1).fit(Xtr, y).predict(Xte)
        elif len(np.unique(y)) < 2:
            out[:, j] = y[0]
        else:
            out[:, j] = RandomForestClassifier(CFG["rf_trees"], min_samples_leaf=CFG["rf_min_leaf"], random_state=seed + j, n_jobs=1).fit(Xtr, y).predict_proba(Xte)[:, 1]
    return label, key, out, None


def summarise_oof(items, splits, need_level=True):
    """items: list of (truth, prediction, baseline prediction) aligned with `splits`, using leak-free OOF thresholds."""
    from sklearn.metrics import roc_auc_score
    lev, need, ars, auc = [], [], [], []
    for y, p, b in items:
        if need_level:
            lev.append(1 - (((p[:, JM] - y[:, JM]) ** 2).mean() + ((p[:, JH] - y[:, JH]) ** 2).mean()) /
                       (((b[:, JM] - y[:, JM]) ** 2).mean() + ((b[:, JH] - y[:, JH]) ** 2).mean()))
            ars.append(1 - np.abs(p[:, 0] - y[:, 0]).mean() / np.abs(b[:, 0] - y[:, 0]).mean())
        need.append(1 - ((p[:, JM] - y[:, JM]) ** 2).mean() / ((b[:, JM] - y[:, JM]) ** 2).mean())
        if len(np.unique(y[:, JM])) == 2 and len(np.unique(p[:, JM])) > 1:
            auc.append(roc_auc_score(y[:, JM], p[:, JM]))

    y_all = np.concatenate([i[0][:, JM] for i in items])
    p_all = np.concatenate([i[1][:, JM] for i in items])
    out = dict(
        splits=len(items), test_predictions=len(y_all), need_treatment=int(y_all.sum()),
        level_error_reduction=round(float(np.mean(lev)), 3) if need_level else np.nan,
        arsenic_error_reduction=round(float(np.mean(ars)), 3) if need_level else np.nan,
        need_error_reduction=round(float(np.mean(need)), 3),
        need_auc=round(float(np.mean(auc)), 3) if auc else np.nan, splits_with_auc=len(auc),
    )

    # Leak-free Leave-One-Fold-Out OOF false-positive rate at 90% and 80% target recall
    for c in (0.9, 0.8):
        fps = []
        for idx_k, sp_k in enumerate(splits):
            rep_k, fold_k = sp_k["repeat"], sp_k["fold"]
            y_cal = np.concatenate([items[j][0][:, JM] for j, sp_j in enumerate(splits) if sp_j["repeat"] == rep_k and sp_j["fold"] != fold_k])
            p_cal = np.concatenate([items[j][1][:, JM] for j, sp_j in enumerate(splits) if sp_j["repeat"] == rep_k and sp_j["fold"] != fold_k])
            y_te, p_te = items[idx_k][0][:, JM], items[idx_k][1][:, JM]
            cuts = np.unique(np.concatenate([p_cal, [0.0]]))[::-1]
            ok_c = [t for t in cuts if (p_cal[y_cal == 1] >= t).mean() >= c - 1e-12]
            tau = ok_c[0] if ok_c else 0.0
            if (y_te == 0).any():
                fps.append(float((p_te[y_te == 0] >= tau).mean()))
        out["treated_without_need_catch_%d" % (c * 100)] = round(float(np.mean(fps)), 3)
    out["caught_at_cut_0p5"] = round(float((p_all[y_all == 1] >= 0.5).mean()), 3)
    out["treated_without_need_at_cut_0p5"] = round(float((p_all[y_all == 0] >= 0.5).mean()), 3)
    return out


def filled(pred, base):
    bad = np.isnan(pred).any(1)
    pred = pred.copy()
    pred[bad] = base[bad]
    return pred, int(bad.sum())


def main():
    from multiprocessing import Pool
    say = Log("10_fewer_locations_and_targets_log.txt")
    s = site()
    splits = [sp for sp in s.splits() if sp["scheme"] == "random"]
    n_init = CFG["n_init"]
    tasks, subsets = [], {}
    for sp in splits:
        rep, fold = sp["repeat"], sp["fold"]
        train = np.sort(np.concatenate([sp["fit"], sp["val"]]))
        for label, keep in FOCUS.items():
            for i in range(1, n_init + 1):
                tasks.append(("nca", "A|" + label, keep, ("random", rep, fold, "nca", i), sp["fit"], sp["val"], train, sp["test"]))
        for n in SIZES:
            rng = rng_for("fewer holes", n, rep, fold)
            sub = rng.permutation(train)[:n]
            n_val = max(4, int(round(n * len(sp["val"]) / len(train))))
            val, fit = np.sort(sub[:n_val]), np.sort(sub[n_val:])
            subsets[(n, rep, fold)] = np.sort(sub)
            for i in range(1, n_init + 1):
                tasks.append(("nca", "B|%d" % n, None, ("random", rep, fold, "nca fewer %d" % n, i), fit, val, np.sort(sub), sp["test"]))
            tasks.append(("rf", "B|%d" % n, (rep, fold), np.sort(sub), sp["test"], 20261208 + 100000 * n + 1000 * rep + 10 * fold))
    say("splits: %d random; automaton fits: %d; random-forest fits: %d" % (len(splits), sum(t[0] == "nca" for t in tasks), sum(t[0] == "rf" for t in tasks)))
    with Pool(min(12, max(1, (os.cpu_count() or 4) - 2))) as pool:
        res = pool.map(run, tasks, chunksize=1)
    truth = {(sp["repeat"], sp["fold"]): s.Y[sp["test"]] for sp in splits}

    # ---- A. target focus
    stored = pd.read_csv(os.path.join(DATA, "cv_predictions.csv"))
    stored = stored[(stored.scheme == "random")]
    rows, kept = [], {}
    for label in FOCUS:
        items, worst = [], 0.0
        for sp in splits:
            rep, fold = sp["repeat"], sp["fold"]
            train = np.sort(np.concatenate([sp["fit"], sp["val"]]))
            rr = [r for r in res if r[0] == "A|" + label and r[1][1:3] == (rep, fold)]
            assert len(rr) == n_init
            p = np.mean([r[2] for r in rr], 0)
            kept.setdefault(label, []).extend(r[3] for r in rr)
            if FOCUS[label] is None:
                st = stored[(stored.method == "nca") & (stored.repeat == rep) & (stored.fold == fold)]
                assert (st.cell_id.to_numpy() == s.loc.cell_id.to_numpy()[sp["test"]]).all()
                worst = max(worst, float(np.abs(st[["pred_" + t for t in TARGETS]].to_numpy() - p).max()))
            items.append((truth[(rep, fold)], p, predict_site(s, train)[s.loc_rows[sp["test"]]]))
        if FOCUS[label] is None:
            say("A. 'all 8 outcomes' against the stored predictions of the main run: largest difference %.2g" % worst)
            assert worst < 1e-4
        need_level = FOCUS[label] is None or JH in FOCUS[label]
        rows.append(dict(trained_on=label, **summarise_oof(items, splits, need_level), iteration_kept_median=int(np.median(kept[label]))))
    A = pd.DataFrame(rows)
    A.loc[~A.trained_on.str.startswith("all"), "arsenic_error_reduction"] = np.nan
    write_csv(A, "10_target_focus.csv", CHECKS)
    say("\nA. target focus (RD-NCA, test locations of the 15 random splits, leak-free OOF decision FP)\n" + A.to_string(index=False))

    # ---- B. fewer holes
    rows = []
    names = ["site", "zone", "zone_infill", "voronoi_1nn", "rule_ca", "rf", "nca"]
    full = {m: [] for m in names[1:]}
    for sp in splits:
        rep, fold = sp["repeat"], sp["fold"]
        st = stored[(stored.repeat == rep) & (stored.fold == fold)]
        b = st[st.method == "site"][["pred_" + t for t in TARGETS]].to_numpy()
        for m in full:
            full[m].append((truth[(rep, fold)], st[st.method == m][["pred_" + t for t in TARGETS]].to_numpy(), b))
    for m in full:
        rows.append(dict(locations_fitted="106-107 (main run)", method=m, cells_given_baseline_value=0, **summarise_oof(full[m], splits)))
    for n in SIZES:
        items, nofill = {m: [] for m in names[1:]}, {"zone": 0, "zone_infill": 0, "voronoi_1nn": 0, "rule_ca": 0}
        for sp in splits:
            rep, fold = sp["repeat"], sp["fold"]
            sub, test = subsets[(n, rep, fold)], sp["test"]
            base = predict_site(s, sub)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pz, nz = filled(predict_zone(s, sub), base)
                pzi, nzi = filled(predict_zone_infill(s, sub), base)
                pv, nv = filled(predict_voronoi_1nn(s, sub), base)
                pc, ncell = filled(predict_rule_ca(s, sub), base)
            nofill["zone"] += nz
            nofill["zone_infill"] += nzi
            nofill["voronoi_1nn"] += nv
            nofill["rule_ca"] += ncell
            y, b = truth[(rep, fold)], base[s.loc_rows[test]]
            items["zone"].append((y, pz[s.loc_rows[test]], b))
            items["zone_infill"].append((y, pzi[s.loc_rows[test]], b))
            items["voronoi_1nn"].append((y, pv[s.loc_rows[test]], b))
            items["rule_ca"].append((y, pc[s.loc_rows[test]], b))
            rf = [r for r in res if r[0] == "B|%d" % n and r[3] is None and r[1] == (rep, fold)]
            assert len(rf) == 1
            items["rf"].append((y, rf[0][2], b))
            rr = [r for r in res if r[0] == "B|%d" % n and r[3] is not None and r[1][1:3] == (rep, fold)]
            assert len(rr) == n_init
            items["nca"].append((y, np.mean([r[2] for r in rr], 0), b))
        for m in names[1:]:
            rows.append(dict(locations_fitted=str(n), method=m, cells_given_baseline_value=nofill.get(m, 0), **summarise_oof(items[m], splits)))
    B = pd.DataFrame(rows)
    write_csv(B, "10_fewer_locations.csv", CHECKS)
    say("\nB. fewer holes (test locations of the 15 random splits; leak-free OOF decision FP)\n" + B.to_string(index=False))


if __name__ == "__main__":
    main()
