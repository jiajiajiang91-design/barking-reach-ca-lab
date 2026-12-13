"""Remediation cover-soil decision evaluated with fold-paired Leave-One-Fold-Out Out-of-Fold (OOF) threshold calibration.

Methodological contract (eliminating cross-model threshold-to-refit mismatch):
  - For each 5-fold repeat `r` and held-out test fold `k` (15 random splits total):
    1. The probability threshold `tau_{r,k}(c)` for target recall `c in {1.0, 0.9, 0.8}` is calibrated on the
       out-of-fold test predictions of the OTHER 4 folds `{j != k}` in repeat `r`.
    2. Out-of-fold recall and false-positive rate on test locations are evaluated on fold `k` using `(p_te^{(r,k)} >= tau_{r,k}(c))`.
    3. Whole-site soil cover area and volume (`PER_CELL_M3 = 15.0 m3` for 600 mm clean cover over 25 m2) are evaluated on THAT
       SAME SPLIT'S OWN FITTED MODEL `M_{r,k}` (`pm_un^{(r,k)} >= tau_{r,k}(c)`, plus observed exceedances at measured cells),
       reporting the 15-split mean (`site_cells_treated`, `site_ha_treated`, `cover_soil_m3`), median (`site_ha_median`), and
       range (`site_ha_min`, `site_ha_max`). Both recall and cover area therefore come from the exact same 15 fold models.
  - Also writes `data/fold_decision_maps.npz` (`all_depths` 15-split whole-site probabilities for `lev_ge_medium` and `asb_detected`)
    so figure 17 and the interactive CA laboratory display exact 15-split cover frequencies and fold-paired trade-off curves.
"""
import os
import sys
import warnings
from decimal import Decimal, ROUND_HALF_UP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import (Site, CFG, DATA, CHECKS, MODELS, TARGETS, NC, HORIZONS, Log, load_model, predict_nca,
                      predict_site, predict_zone, predict_zone_infill, predict_voronoi_1nn, predict_rule_ca, write_csv)
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

PER_CELL_M3 = 15.0
CELL_HA = 25.0 / 10000.0
METHODS = ["zone", "zone_infill", "voronoi_1nn", "rule_ca", "rf", "nca"]
CATCH = [1.0, 0.9, 0.8]
JM, JA = TARGETS.index("lev_ge_medium"), TARGETS.index("asb_detected")
say = Log("09_decision_log.txt")

TH = pd.read_csv(os.path.join(DATA, "targets_by_horizon.csv"))
PH = pd.read_csv(os.path.join(DATA, "cv_predictions_horizons.csv"))
PH = PH[(PH.scheme == "random") & PH.method.isin(METHODS)]


def r6_vec(a):
    a = np.asarray(a, float)
    out = np.full(a.shape, np.nan, dtype=np.float64)
    ok = np.isfinite(a)
    out[ok] = [float("%.6g" % v) for v in a[ok]]
    return out


def combine_prob(p_lev, p_asb, definition):
    if definition == "park_asb":
        return 1.0 - (1.0 - p_lev) * (1.0 - p_asb)
    return p_lev


def prob_frame(frame, prefix, definition):
    return combine_prob(frame[prefix + "lev_ge_medium"].to_numpy(float),
                        frame[prefix + "asb_detected"].to_numpy(float), definition)


def need_series(t_df, definition):
    if definition == "park":
        return t_df.set_index("cell_id").lev_ge_medium
    has_any = t_df.lev_ge_medium.notna() | t_df.asb_detected.notna()
    both_zero = (t_df.lev_ge_medium == 0) & (t_df.asb_detected == 0)
    any_one = (t_df.lev_ge_medium == 1) | (t_df.asb_detected == 1)
    val = np.where(any_one, 1.0, np.where(both_zero, 0.0, np.nan))
    val = np.where(has_any, val, np.nan)
    return pd.Series(val, index=t_df.cell_id)


def ha_from_cells(n_cells_num, denom_splits=1):
    return float((Decimal(int(round(n_cells_num))) / Decimal(400 * denom_splits)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def build_fold_maps(horizon):
    """Returns dict[method] -> float64 array of shape (15, n_cells, 2) holding r6-rounded (lev_ge_medium, asb_detected) whole-site predictions."""
    s = Site(horizon)
    splits = sorted([sp for sp in s.splits() if sp["scheme"] == "random"], key=lambda x: (x["repeat"], x["fold"]))
    n_x = s.X.shape[1]
    out = {m: np.zeros((len(splits), s.n, 2), dtype=np.float64) for m in METHODS}
    pref = "" if horizon == "all_depths" else (horizon + "_")

    for idx_s, sp in enumerate(splits):
        rep, fold = sp["repeat"], sp["fold"]
        train = np.sort(np.concatenate([sp["fit"], sp["val"]]))
        sv = predict_site(s, train)[0]

        pz = predict_zone(s, train)
        pzi = predict_zone_infill(s, train)
        pv = predict_voronoi_1nn(s, train)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            prc = predict_rule_ca(s, train)

        prf = np.zeros((s.n, 2), dtype=np.float64)
        for b_idx, j in enumerate((JM, JA)):
            tr_j = train[np.isfinite(s.Y[train, j])]
            yv = s.Y[tr_j, j]
            seed = 20261208 + 1000 * rep + 10 * fold + j
            if len(np.unique(yv)) < 2:
                prf[:, b_idx] = yv[0] if len(yv) else sv[j]
            else:
                clf = RandomForestClassifier(CFG["rf_trees"], min_samples_leaf=CFG["rf_min_leaf"], random_state=seed, n_jobs=1).fit(s.X[s.loc_rows[tr_j]], yv)
                prf[:, b_idx] = clf.predict_proba(s.X)[:, 1]

        nets = [load_model(os.path.join(MODELS, "%srandom_r%d_f%d_nca_i%d.npz" % (pref, rep, fold, i)), n_x) for i in range(1, CFG["n_init"] + 1)]
        pnca = np.mean([predict_nca(s, mod, sc.z(s.Y), train, sc) for mod, sc in nets], axis=0)

        raw_map = {
            "zone": pz[:, [JM, JA]],
            "zone_infill": pzi[:, [JM, JA]],
            "voronoi_1nn": pv[:, [JM, JA]],
            "rule_ca": prc[:, [JM, JA]],
            "rf": prf,
            "nca": pnca[:, [JM, JA]],
        }
        for m, arr in raw_map.items():
            c0 = np.where(np.isfinite(arr[:, 0]), arr[:, 0], sv[JM])
            c1 = np.where(np.isfinite(arr[:, 1]), arr[:, 1], sv[JA])
            out[m][idx_s, :, 0] = r6_vec(c0)
            out[m][idx_s, :, 1] = r6_vec(c1)
    return s, splits, out


def eval_method_oof_paired(d_m, need_loc, fold_maps_m, un_mask, need_samp_count, n_soil, definition, method, target_c, posthoc=False):
    fold_records = []
    for idx_f, ((rep, fold), g) in enumerate(d_m.groupby(["repeat", "fold"], sort=True)):
        yv = need_loc.reindex(g.cell_id).to_numpy(float)
        pv = prob_frame(g, "pred_", definition)
        ok = np.isfinite(yv) & np.isfinite(pv)
        pm_un_f = combine_prob(fold_maps_m[idx_f, un_mask, 0].astype(np.float64),
                               fold_maps_m[idx_f, un_mask, 1].astype(np.float64), definition)
        fold_records.append((int(rep), int(fold), yv[ok], pv[ok], pm_un_f))

    y_all = np.concatenate([x[2] for x in fold_records])
    p_all = np.concatenate([x[3] for x in fold_records])

    if target_c is None:
        taus = [0.5] * len(fold_records)
        treats = [x[3] >= 0.5 for x in fold_records]
    elif posthoc:
        cuts = np.unique(np.concatenate([p_all, [0.0]]))[::-1]
        ok_c = [t for t in cuts if (p_all[y_all == 1] >= t).mean() >= target_c - 1e-12]
        tau_ph = float(ok_c[0]) if ok_c else 0.0
        taus = [tau_ph] * len(fold_records)
        treats = [x[3] >= tau_ph for x in fold_records]
    else:
        taus, treats = [], []
        for rep_i, fold_k, y_te, p_te, _ in fold_records:
            y_cal = np.concatenate([x[2] for x in fold_records if x[0] == rep_i and x[1] != fold_k])
            p_cal = np.concatenate([x[3] for x in fold_records if x[0] == rep_i and x[1] != fold_k])
            if (y_cal == 1).any():
                cuts = np.unique(np.concatenate([p_cal, [0.0]]))[::-1]
                ok_c = [t for t in cuts if (p_cal[y_cal == 1] >= t).mean() >= target_c - 1e-12]
                tau = float(ok_c[0]) if ok_c else 0.0
            else:
                tau = 0.5
            taus.append(tau)
            treats.append(p_te >= tau)

    treat_all = np.concatenate(treats)
    cells_per_split = [int((rec[4] >= tau_f).sum()) + need_samp_count for rec, tau_f in zip(fold_records, taus)]
    cells_sum = int(sum(cells_per_split))
    n_sp = len(cells_per_split)
    cells_mean = cells_sum / float(n_sp)
    cells_int = int(round(cells_mean))
    med_cells = float(np.median(cells_per_split))
    return dict(
        definition=definition,
        method=method,
        catch_at_least=target_c if target_c is not None else np.nan,
        cut_off=round(float(np.mean(taus)), 4),
        test_predictions=len(y_all),
        need_treatment=int((y_all == 1).sum()),
        share_caught=round(float(treat_all[y_all == 1].mean()), 3) if (y_all == 1).any() else np.nan,
        missed=int((~treat_all[y_all == 1]).sum()),
        share_treated_without_need=round(float(treat_all[y_all == 0].mean()), 3) if (y_all == 0).any() else np.nan,
        share_of_locations_treated=round(float(treat_all.mean()), 3),
        site_cells_treated=cells_int,
        site_ha_treated=float((Decimal(cells_sum) / Decimal(400 * n_sp)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        site_ha_median=float((Decimal(str(med_cells)) / Decimal(400)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        site_ha_min=ha_from_cells(min(cells_per_split)),
        site_ha_max=ha_from_cells(max(cells_per_split)),
        min_m3=int(min(cells_per_split) * int(PER_CELL_M3)),
        max_m3=int(max(cells_per_split) * int(PER_CELL_M3)),
        site_share_of_soil=round(cells_mean / n_soil, 3),
        cover_soil_m3=int(round(cells_mean * PER_CELL_M3)),
    )


all_horizon_rows = []
leak_audit_rows = []

for h in HORIZONS:
    s, splits, fold_maps = build_fold_maps(h)
    if h == "all_depths":
        np.savez_compressed(os.path.join(DATA, "fold_decision_maps.npz"), **fold_maps)

    t_h = TH[TH.horizon == h].reset_index(drop=True)
    p_h = PH[PH.horizon == h]
    soil_mask = s.cells.soil.to_numpy() == 1
    n_soil = int(soil_mask.sum())

    for definition in ("park", "park_asb"):
        need_loc = need_series(t_h, definition)
        obs_need = need_loc.reindex(s.cells.cell_id)
        has_obs = obs_need.notna().to_numpy()
        un_mask = soil_mask & (~has_obs)
        need_samp = int((obs_need[soil_mask & has_obs] == 1.0).sum())
        n_valid_loc = int(need_loc.notna().sum())
        n_pos_loc = int((need_loc == 1.0).sum())
        say("\n== [%s | %s] %d of %d measured locations need treatment (soil cells=%d, unmeasured=%d) ==" % (
            h, definition, n_pos_loc, n_valid_loc, n_soil, int(un_mask.sum())))

        for m in METHODS:
            d_m = p_h[p_h.method == m]
            targets = [None] if m == "voronoi_1nn" else CATCH
            for c in targets:
                row_oof = eval_method_oof_paired(d_m, need_loc, fold_maps[m], un_mask, need_samp, n_soil, definition, m, c, posthoc=False)
                all_horizon_rows.append(dict(horizon=h, calibration="oof_fold_paired", **row_oof))

                if h == "all_depths" and c is not None:
                    row_ph = eval_method_oof_paired(d_m, need_loc, fold_maps[m], un_mask, need_samp, n_soil, definition, m, c, posthoc=True)
                    leak_audit_rows.append(dict(
                        definition=definition, method=m, catch_target=c,
                        oof_cut_off=row_oof["cut_off"], oof_share_caught=row_oof["share_caught"],
                        oof_false_positive=row_oof["share_treated_without_need"], oof_ha_mean=row_oof["site_ha_treated"],
                        oof_ha_min=row_oof["site_ha_min"], oof_ha_max=row_oof["site_ha_max"], oof_cover_m3=row_oof["cover_soil_m3"],
                        posthoc_cut_off=row_ph["cut_off"], posthoc_share_caught=row_ph["share_caught"],
                        posthoc_false_positive=row_ph["share_treated_without_need"], posthoc_ha_mean=row_ph["site_ha_treated"],
                        posthoc_cover_m3=row_ph["cover_soil_m3"],
                    ))

        blanket_ha = round(n_soil * CELL_HA, 2)
        blanket_m3 = int(n_soil * PER_CELL_M3)
        blanket = dict(
            definition=definition, method="cover every soil cell", catch_at_least=1.0, cut_off=0.0,
            test_predictions=3 * n_valid_loc, need_treatment=3 * n_pos_loc,
            share_caught=1.0, missed=0, share_treated_without_need=1.0, share_of_locations_treated=1.0,
            site_cells_treated=n_soil, site_ha_treated=blanket_ha, site_ha_median=blanket_ha,
            site_ha_min=blanket_ha, site_ha_max=blanket_ha, min_m3=blanket_m3, max_m3=blanket_m3,
            site_share_of_soil=1.0, cover_soil_m3=blanket_m3,
        )
        all_horizon_rows.append(dict(horizon=h, calibration="oof_fold_paired", **blanket))

DF_H = pd.DataFrame(all_horizon_rows)
write_csv(DF_H, "09_decision_by_horizon.csv", CHECKS)

DF_MAIN = DF_H[DF_H.horizon == "all_depths"].drop(columns=["horizon", "calibration"]).reset_index(drop=True)
write_csv(DF_MAIN, "09_decision.csv", CHECKS)

DF_AUDIT = pd.DataFrame(leak_audit_rows)
write_csv(DF_AUDIT, "09_decision_leakage_audit.csv", CHECKS)

for h in HORIZONS:
    say("\n--- Fold-paired OOF remediation cover summary: horizon = %s ---" % h)
    say(DF_H[DF_H.horizon == h].drop(columns=["horizon", "calibration"]).to_string(index=False))

say("\n--- Fold-paired OOF vs post-hoc test-set threshold audit (`all_depths`) ---")
say(DF_AUDIT.to_string(index=False))
