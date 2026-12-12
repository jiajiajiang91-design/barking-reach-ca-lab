"""Maps of the whole site from each method across `all_depths`, `shallow_0_1m`, and `deep_gt_1m`.

zone, voronoi_1nn, rule_ca: preset rules (0 trained weights).
rf: random forest.
nca: trained RD-NCA (5 starting points averaged), trained for the median number of iterations kept in the random splits of script 03.
At a sampled cell (where that horizon was measured), each map carries the measured value.
Output: data/maps_cells.csv             one row per cell (`all_depths`, 8 outcomes x methods)
        data/maps_cells_horizons.csv    whole-site maps for `shallow_0_1m`, `deep_gt_1m`, and `all_depths`
        data/ca_steps.npz               state of RD-NCA and preset-rule CA after selected steps
        data/final_curves.csv           loss of the final fits by iteration
        checks/06_map_groups.csv, checks/06_map_agreement.csv, checks/06_final_maps_log.txt
"""
import os
import sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import (Site, Scaler, CFG, DATA, CHECKS, MODELS, TARGETS, NT, NC, ZONES, HORIZONS, Log, train_nca, predict_nca, save_model,
                      predict_zone, predict_zone_infill, predict_voronoi_1nn, predict_rule_ca, rule_ca_sources, write_csv)

STEPS_SHOWN = (0, 1, 2, 4, 8, 16)
RULE_STEPS_SHOWN = (0, 1, 2, 4, 8, 24)


def fit_final_task(args):
    horizon, init = args
    s = Site(horizon)
    allp = np.arange(len(s.loc))
    sc = Scaler(s.Y, allp)
    Yz = sc.z(s.Y)
    fh_path = os.path.join(DATA, "cv_fits_horizons.csv")
    if os.path.exists(fh_path):
        FH = pd.read_csv(fh_path)
        iters = int(FH[(FH.horizon == horizon) & (FH.scheme == "random") & (FH.variant == "nca")].best_iteration.median())
    else:
        F = pd.read_csv(os.path.join(DATA, "cv_fits.csv"))
        iters = int(F[(F.scheme == "random") & (F.variant == "nca")].best_iteration.median())
    iters = max(iters, 20)
    key = ("final", init) if horizon == "all_depths" else (horizon, "final", init)
    model, curve, _, _ = train_nca(s, Yz, allp, None, key, fixed_iters=iters, scaler=sc)
    if horizon == "all_depths":
        save_model(model, sc, os.path.join(MODELS, "final_nca_i%d.npz" % init))
    else:
        save_model(model, sc, os.path.join(MODELS, "%s_final_nca_i%d.npz" % (horizon, init)))
    curve.insert(0, "init", init)
    tr_out = predict_nca(s, model, Yz, allp, sc, trace=True) if (horizon == "all_depths" and init == 1) else None
    return horizon, init, predict_nca(s, model, Yz, allp, sc), curve, tr_out, iters


def main():
    from multiprocessing import Pool
    say = Log("06_final_maps_log.txt")
    tasks = [(h, i) for h in HORIZONS for i in range(1, CFG["n_init_final"] + 1)]
    with Pool(min(10, len(tasks))) as pool:
        res_all = pool.map(fit_final_task, tasks)

    h_frames = []
    for h in HORIZONS:
        s = Site(h)
        allp = np.arange(len(s.loc))
        res = sorted([r for r in res_all if r[0] == h], key=lambda x: x[1])
        say("horizon %-13s: trained RD-NCA (%d starting points, %d iterations each)" % (h, len(res), res[0][5]))
        rc_pred, rc_steps, rc_hist = predict_rule_ca(s, allp, return_steps=(h == "all_depths")) if h == "all_depths" else (predict_rule_ca(s, allp), 0, None)
        preds = {
            "zone": predict_zone(s, allp),
            "zone_infill": predict_zone_infill(s, allp),
            "voronoi_1nn": predict_voronoi_1nn(s, allp),
            "rule_ca": rc_pred,
            "nca": np.mean([r[2] for r in res], axis=0),
        }
        rf = np.zeros((s.n, NT))
        for j in range(NT):
            tr_j = allp[np.isfinite(s.Y[allp, j])]
            yv = s.Y[tr_j, j]
            M = RandomForestRegressor if j < NC else RandomForestClassifier
            if j >= NC and len(np.unique(yv)) < 2:
                rf[:, j] = yv[0]
            else:
                m = M(CFG["rf_trees"], min_samples_leaf=CFG["rf_min_leaf"], random_state=20261208 + j, n_jobs=1).fit(s.X[s.loc_rows[tr_j]], yv)
                rf[:, j] = m.predict(s.X) if j < NC else m.predict_proba(s.X)[:, 1]
        preds["rf"] = rf
        spread = np.std([r[2] for r in res], axis=0)

        out = s.cells[["cell_id", "row", "col", "easting", "northing", "zone", "soil", "sampled"]].copy()
        for m in ("zone", "zone_infill", "voronoi_1nn", "rule_ca", "rf", "nca"):
            p = preds[m].copy()
            for j in range(NT):
                ok_obs = np.isfinite(s.Y[:, j])
                p[s.loc_rows[ok_obs], j] = s.Y[ok_obs, j]      # measured cells in this horizon carry their measured value
            for j, t in enumerate(TARGETS):
                out["%s_%s" % (m, t)] = p[:, j]
        for j, t in enumerate(TARGETS):
            out["nca_spread_%s" % t] = spread[:, j]

        out_h = out.copy()
        out_h.insert(0, "horizon", h)
        h_frames.append(out_h)

        if h == "all_depths":
            # Main maps_cells.csv preserves schema for downstream scripts & figures
            keep_cols = ["cell_id", "row", "col", "easting", "northing", "zone", "soil", "sampled"]
            for m in ("zone", "zone_infill", "voronoi_1nn", "rule_ca", "rf", "nca"):
                keep_cols += ["%s_%s" % (m, t) for t in TARGETS]
            keep_cols += ["nca_spread_%s" % t for t in TARGETS]
            write_csv(out[keep_cols], "maps_cells.csv")
            write_csv(pd.concat([r[3] for r in res], ignore_index=True)[["init", "iteration", "loss_hidden"]], "final_curves.csv")

            trace = res[0][4]
            src, v_steps, v_hist = rule_ca_sources(s, allp, return_steps=True)
            np.savez_compressed(
                os.path.join(DATA, "ca_steps.npz"),
                steps=np.array(STEPS_SHOWN),
                rule_steps_shown=np.array(RULE_STEPS_SHOWN),
                nca=np.stack([trace[k] for k in STEPS_SHOWN]).astype(np.float32),
                rule_val=np.stack([rc_hist[min(k, rc_steps)] for k in RULE_STEPS_SHOWN]).astype(np.float32),
                rule_src=np.stack([v_hist[min(k, v_steps)] for k in STEPS_SHOWN]),
                rule_steps=rc_steps,
                voronoi_steps=v_steps,
            )

            un = (s.cells.soil.to_numpy() == 1) & (s.cells.sampled.to_numpy() == 0)
            say("soil cells without a sample:", int(un.sum()))
            inf = s.cells["d6_infilled_n"].to_numpy() == 1
            j = TARGETS.index("lev_ge_medium")
            rows = []
            for z in range(len(ZONES)):
                for flag, name in ((True, "infilled"), (False, "not infilled")):
                    cell = un & (s.zone == z) & (inf == flag)
                    loc = (s.loc_zone == z) & (inf[s.loc_rows] == flag)
                    rows.append(dict(
                        zone=ZONES[z], infilled_land=name, cells_without_sample=int(cell.sum()), sampled_locations=int(loc.sum()),
                        measured_medium_or_high=int(s.Y[loc, j].sum()), measured_share=s.Y[loc, j].mean() if loc.any() else np.nan,
                        **{"p_" + m: preds[m][cell, j].mean() if cell.any() else np.nan for m in ("zone", "rule_ca", "rf", "nca")}
                    ))
            g = pd.DataFrame(rows)
            write_csv(g, "06_map_groups.csv", CHECKS)
            say("\nmean predicted probability of 'medium or high' in cells without a sample (`all_depths`):")
            say(g.to_string(index=False, float_format=lambda v: "%.2f" % v))
            say("\nexpected area at medium or high, cells without a sample (ha): " +
                ", ".join("%s %.2f" % (m, preds[m][un, j].sum() * 25 / 1e4) for m in ("zone", "rule_ca", "rf", "nca")))
            ag = []
            ms = ("zone", "rule_ca", "rf", "nca")
            for t in ("As", "Pb", "CN", "BaP", "TPH", "asb_detected", "lev_ge_medium"):
                k = TARGETS.index(t)
                for a in range(4):
                    for b in range(a + 1, 4):
                        ag.append(dict(outcome=t, method_a=ms[a], method_b=ms[b], cells=int(un.sum()),
                                       spearman_rho=spearmanr(preds[ms[a]][un, k], preds[ms[b]][un, k])[0],
                                       mean_absolute_difference=np.abs(preds[ms[a]][un, k] - preds[ms[b]][un, k]).mean()))
            write_csv(pd.DataFrame(ag), "06_map_agreement.csv", CHECKS)
            say("\nspread of the trained RD-NCA over its 5 starting points (cells without a sample): median %.3f for 'medium or high', %.3f log10 units for arsenic" % (
                np.median(spread[un, j]), np.median(spread[un, 0])))

    write_csv(pd.concat(h_frames, ignore_index=True), "maps_cells_horizons.csv")


if __name__ == "__main__":
    main()
