"""Runs the lab with the main settings of folder 10 and compares every result with the files that folder 10 wrote.

Compared, as the 6-significant-digit text that write_csv produces:
  splits                    data/splits.csv
  test predictions          data/cv_predictions.csv          (9 methods, 20 splits)
  score summary             checks/04_scores_summary.csv     (random and block, 9 methods x 7 outcomes, all columns)
  layer shuffling           checks/05_importance.csv         (neural CA and neural CA with layers only)
  whole-site maps           data/maps_cells.csv              (6 methods x 8 outcomes, spread of the 5 fits)
  remediation decision      checks/09_decision.csv           (fold-paired OOF, 6 methods, all 14 numeric columns)
  nearest-pair test         09_数据清洗与图层/checks/03_noise_by_scale.csv
  infilled land, Spearman   09_数据清洗与图层/checks/08_associations.csv
  fewer locations (40)      checks/10_fewer_locations.csv    (6 methods; 3 decimals, as written there)
  outcomes trained          checks/10_target_focus.csv       (level only; needs treatment only; 3 decimals)
Output: checks/main_settings_check.txt.  About 8 minutes on 20 processes.
Run from the lab folder: D:/anaconda3/python.exe -X utf8 -I check_main_settings.py
"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                                    # noqa: E402
import pandas as pd                                   # noqa: E402
import lab_core as lc                                 # noqa: E402

OUT = os.path.join(lc.LAB, "checks")
LINES = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LINES.append(s)


def g6(v):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return ""
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    return "%.6g" % v


def compare(mine, ref, keys, cols, label):
    """mine, ref: DataFrames; ref read with dtype=str. Counts cells whose 6-digit text differs."""
    m = mine.copy()
    for c in cols:
        m[c] = [g6(v) for v in m[c]]
    for k in keys:
        m[k] = m[k].astype(str)
        ref[k] = ref[k].astype(str)
    j = ref[keys + cols].merge(m[keys + cols], on=keys, how="left", suffixes=("_ref", "_lab"), indicator=True)
    missing = int((j["_merge"] != "both").sum())
    bad = []
    for c in cols:
        a, b = j[c + "_ref"].fillna(""), j[c + "_lab"].fillna("")
        diff = a != b
        for _, r in j[diff].head(3).iterrows():
            bad.append("%s %s: folder 10 %s, lab %s" % (c, "|".join(str(r[k]) for k in keys), r[c + "_ref"], r[c + "_lab"]))
        bad += [None] * max(0, int(diff.sum()) - 3)
    n = len(j) * len(cols)
    say("%-46s %6d rows x %2d columns: %s" % (label, len(j), len(cols), "identical" if not bad and not missing else "%d differ, %d rows missing" % (len(bad), missing)))
    for b in [b for b in bad if b][:6]:
        say("      " + b)
    return n, len(bad) + missing


def measures(res):
    """The columns of 10_fewer_locations.csv / 10_target_focus.csv, per method, from one lab run."""
    sm, nd = res["summary"], res["need"].set_index("method")
    out = {}
    for m in nd.index:
        sk = lambda o: (lambda r: float(r.skill_mean.iloc[0]) if len(r) else np.nan)(sm[(sm.method == m) & (sm.outcome == o)])
        r = nd.loc[m]
        out[m] = dict(level_error_reduction=sk("level"), arsenic_error_reduction=sk("As"), need_error_reduction=r.need_error_reduction, need_auc=r.need_auc,
                      splits_with_auc=r.splits_with_auc, treated_without_need_catch_90=r.treated_without_need_catch_90, treated_without_need_catch_80=r.treated_without_need_catch_80)
    return out


def check_fewer_and_focus():
    total, wrong = 0, 0

    def same(label, mine, ref, cols):
        nonlocal total, wrong
        bad = []
        for c in cols:
            a, b = ref[c], mine[c]
            if (pd.isna(a) and pd.isna(b)) or (not pd.isna(a) and not pd.isna(b) and abs(round(float(b), 3) - float(a)) < 1e-9):
                continue
            bad.append("%s: folder 10 %s, lab %s" % (c, a, b))
        total += len(cols)
        wrong += len(bad)
        say("%-46s %6d values: %s" % (label, len(cols), "identical" if not bad else "; ".join(bad)))

    F = pd.read_csv(os.path.join(lc.D_TRAIN, "checks", "10_fewer_locations.csv"))
    t = time.time()
    res = lc.run_experiment(dict(locations=40))
    say("fewer locations (40): %d fits in %.0f s" % (len(res["fits"]), time.time() - t))
    mine = measures(res)
    cols = ["level_error_reduction", "arsenic_error_reduction", "need_error_reduction", "need_auc", "splits_with_auc", "treated_without_need_catch_90", "treated_without_need_catch_80"]
    for m in ("zone", "zone_infill", "voronoi_1nn", "rule_ca", "rf", "nca"):
        same("10_fewer_locations.csv (40, %s)" % m, mine[m], F[(F.locations_fitted == "40") & (F.method == m)].iloc[0], cols)
    A = pd.read_csv(os.path.join(lc.D_TRAIN, "checks", "10_target_focus.csv")).set_index("trained_on")
    for label, targets in (("level only (2 outcomes)", ["lev_ge_medium", "lev_high"]), ("needs treatment only (1 outcome)", ["lev_ge_medium"])):
        t = time.time()
        res = lc.run_experiment(dict(targets=targets, rf=False))
        mine = measures(res)["nca"]
        mine["iteration_kept_median"] = int(res["fits"].best_iteration.median())
        say("%s: %d fits in %.0f s" % (label, len(res["fits"]), time.time() - t))
        cols = ["need_error_reduction", "need_auc", "splits_with_auc", "treated_without_need_catch_90", "treated_without_need_catch_80", "iteration_kept_median"]
        if len(targets) == 2:
            cols.insert(0, "level_error_reduction")
        same("10_target_focus.csv (%s)" % label.split(" (")[0], mine, A.loc[label], cols)
    return total, wrong


def main():
    t0 = time.time()
    total, wrong = 0, 0
    say("Lab with the main settings of folder 10, compared with the files of folder 10 (6 significant digits).")
    say("code:", lc.code_versions())
    # splits
    ref = pd.read_csv(os.path.join(lc.D_TRAIN, "data", "splits.csv"))
    rows = []
    for sch in ("random", "block"):
        for sp in lc.make_splits(lc.settings_of(dict(scheme=sch))):
            for role, name in (("fit", "fit"), ("val", "validation"), ("test", "test")):
                rows += [dict(scheme=sp["scheme"], repeat=sp["repeat"], fold=sp["fold"], cell_id=lc.CELL_IDS[i], role=name) for i in sp[role]]
    m = pd.DataFrame(rows)
    a = ref[["scheme", "repeat", "fold", "cell_id", "role"]].sort_values(["scheme", "repeat", "fold", "cell_id"]).to_numpy().tolist()
    b = m.sort_values(["scheme", "repeat", "fold", "cell_id"]).to_numpy().tolist()
    say("%-46s %6d rows: %s" % ("splits.csv", len(a), "identical" if a == b else "DIFFERENT"))
    total += len(a)
    wrong += 0 if a == b else 1
    # cross-validation, both schemes, three variants
    res = {}
    for sch in ("random", "block"):
        S = dict(scheme=sch, variants=["nca", "nca_layers", "nca_seeds"])
        t = time.time()
        res[sch] = lc.run_experiment(S, progress=lambda i, n, r: (print("  %s %d/%d  %s" % (sch, i, n, lc.describe_result(r)), flush=True)), importance=(sch == "random"))
        say("%s: %d fits in %.0f s" % (sch, len(res[sch]["fits"]), time.time() - t))
    P = pd.concat([res[s]["predictions"] for s in ("random", "block")], ignore_index=True)
    pc = ["pred_" + t for t in lc.TARGETS]
    n, w = compare(P, pd.read_csv(os.path.join(lc.D_TRAIN, "data", "cv_predictions.csv"), dtype=str), ["scheme", "repeat", "fold", "cell_id", "method"], pc, "cv_predictions.csv")
    total += n; wrong += w
    summ = pd.concat([res[s]["summary"] for s in ("random", "block")], ignore_index=True)
    cols = ["splits", "score_mean", "score_site_mean", "rmse_log10_mean", "rmse_site_mean", "skill_mean", "skill_min", "skill_max", "splits_better_than_site", "skill_pooled", "rmse_skill_pooled"]
    n, w = compare(summ, pd.read_csv(os.path.join(lc.D_TRAIN, "checks", "04_scores_summary.csv"), dtype=str), ["scheme", "method", "outcome"], cols, "04_scores_summary.csv")
    total += n; wrong += w
    imp = res["random"]["importance"]
    ref = pd.read_csv(os.path.join(lc.D_TRAIN, "checks", "05_importance.csv"), dtype=str)
    ref = ref[ref.method.isin(["nca", "nca_layers"])]
    icols = [c for c in ref.columns if c not in ("method", "layer", "label")]
    n, w = compare(imp, ref, ["method", "layer"], icols, "05_importance.csv (nca, nca_layers)")
    total += n; wrong += w
    # whole-site model
    iters = lc.final_iterations(res["random"])
    say("whole-site model: %d iterations (median kept in the random splits)" % iters)
    fin = lc.run_final({}, iters)
    M = pd.read_csv(os.path.join(lc.D_TRAIN, "data", "maps_cells.csv"), dtype=str)
    mine = pd.DataFrame({"cell_id": M.cell_id})
    mcols = []
    for meth in ("zone", "zone_infill", "voronoi_1nn", "rule_ca", "rf", "nca"):
        for j, t in enumerate(lc.TARGETS):
            mine["%s_%s" % (meth, t)] = fin["maps"][meth][:, j]
            mcols.append("%s_%s" % (meth, t))
    for j, t in enumerate(lc.TARGETS):
        mine["nca_spread_" + t] = fin["spread"][:, j]
        mcols.append("nca_spread_" + t)
    n, w = compare(mine, M, ["cell_id"], mcols, "maps_cells.csv")
    total += n; wrong += w
    dec = pd.concat([lc.decision(res["random"]["predictions"], res["random"]["fold_maps"], d) for d in ("park", "park_asb")], ignore_index=True)
    ref = pd.read_csv(os.path.join(lc.D_TRAIN, "checks", "09_decision.csv"), dtype=str)
    ref = ref[ref.method != "cover every soil cell"].copy()
    dec["catch_at_least"] = [("" if not np.isfinite(v) else g6(v)) for v in dec.catch_at_least]
    ref["catch_at_least"] = ref.catch_at_least.fillna("")
    dcols = ["cut_off", "test_predictions", "need_treatment", "share_caught", "missed", "share_treated_without_need", "share_of_locations_treated",
             "site_cells_treated", "site_ha_treated", "site_ha_median", "site_ha_min", "site_ha_max", "site_share_of_soil", "cover_soil_m3"]
    n, w = compare(dec, ref, ["definition", "method", "catch_at_least"], dcols, "09_decision.csv")
    total += n; wrong += w
    # folder 09 checks
    NS = lc.nearest_pairs_test()
    ref = pd.read_csv(os.path.join(lc.D_LAYERS, "checks", "03_noise_by_scale.csv"))
    rounding = dict(same_hole_two_depths=3, nearest_location_same_zone=3, nearest_distance_median_m=1, any_two_locations_same_zone=3, two_locations_different_zones=3,
                    p_nearest_closer_than_shuffled=4, p_nearest_adjusted_over_5_variables=4)
    for c, d in rounding.items():
        NS[c] = NS[c].round(d)
    for c in list(rounding) + ["n_same_hole", "n_nearest", "n_same_zone"]:
        ref[c] = [g6(v) for v in ref[c]]
    n, w = compare(NS, ref, ["variable"], list(rounding) + ["n_same_hole", "n_nearest", "n_same_zone"], "09 03_noise_by_scale.csv")
    total += n; wrong += w
    tab, rho, _ = lc.infill_test()
    ref = pd.read_csv(os.path.join(lc.D_LAYERS, "checks", "08_associations.csv"))
    ref = ref[ref.variable == "d6_infilled"].set_index("indicator").effect
    bad = [k for k in rho if round(rho[k], 3) != ref[k]]
    say("%-46s %6d values: %s" % ("09 08_associations.csv (d6_infilled, rho)", len(rho), "identical" if not bad else "differ: %s" % bad))
    say("infilled land: %d of %d inside and %d of %d outside at level medium or high (Fisher p %.2g)" % (tab["inside_need"], tab["inside_n"], tab["outside_need"], tab["outside_n"], tab["p_fisher"]))
    total += len(rho); wrong += len(bad)
    # fewer locations and outcomes trained (10_fewer_locations_and_targets.py)
    n, w = check_fewer_and_focus()
    total += n; wrong += w
    say("")
    say("values compared: %d; differing: %d; time %.0f s" % (total, wrong, time.time() - t0))
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "main_settings_check.txt"), "w", encoding="utf-8").write("\n".join(LINES) + "\n")
    rid = lc.save_run(res["random"], "论文主设置复现", final=fin)
    say("saved as run", rid)


if __name__ == "__main__":
    main()
