"""Step 2. Cleaning and noise level of the Phase 1 soil data.

Each cleaning decision is listed in data/cleaning_decisions.csv with its count, what the count covers, the rule applied
and the basis. No measured value is deleted or altered; rules only say how a result is written as a number and how rows
are grouped. Pages of CL:AIRE (2020) are given as the page of the PDF file with the printed page in brackets.

Input : folders 02, 03, 06, 07 (read only); data/black_ash_holes.csv (script 02).
Output: data/samples_clean.csv        one row per Phase 1 sample (304), indicators as numbers + flags
        data/holes_clean.csv          one row per Made Ground hole (121), highest value over its samples
        data/cells_clean.csv          one row per 5 m cell holding a Made Ground hole (117)
        data/zone_summary.csv         per Arup zone and indicator (hole level)
        data/cleaning_decisions.csv
        checks/03_completeness.csv, 03_detection_limit_rule.csv, 03_distribution_type.csv,
        checks/03_duplicate_analyses.csv, 03_row_unit_effect.csv, 03_row_unit_level.csv, 03_noise_by_scale.csv, 03_clean_log.txt
Random numbers: one permutation test per variable, seed 20261208, 5,000 shuffles.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/03_clean.py
"""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, CHECKS, ZONES, Log, read_long, read_samples, hole_table, criteria, INDICATORS, TPH_IDS, GENERAL

say = Log("03_clean_log.txt")
L, S, H, CRIT = read_long(), read_samples(), hole_table(), criteria()
DEC = []


def decide(issue, count, covers, rule, basis, alternative=""):
    DEC.append(dict(issue=issue, count=count, count_covers=covers, rule_applied=rule, basis=basis, alternative_not_applied=alternative))


# ---------- sample table ----------
T = S[["sample_col_index", "hole_id", "strata", "depth_m", "date_sampled"]].set_index("sample_col_index")
T["date_flag"] = np.where(T.date_sampled.str[-4:] != "2020", "year printed outside the 2020 investigation", "")
decide("sampling date printed as 2010", int((T.date_flag != "").sum()), "samples, all strata", "kept as printed and flagged; dates are not a model input",
       "Arup 2021 Seg001 p.20-25: Phase 1 fieldwork February-July 2020")


def one_value(m):
    """One value per sample from rows of one determinand: highest detected value; if none detected, the detection limit."""
    det = m[m.below_lod == 0].groupby("sample_col_index").value_num.max()
    lod = m[m.below_lod == 1].groupby("sample_col_index").value_num.min()
    idx = det.index.union(lod.index)
    v = det.reindex(idx)
    b = v.isna()
    v = v.fillna(lod.reindex(idx))
    return v, b.astype(int)


KEYS = []
for key, rx, lab, unit in INDICATORS:
    m = L[L.determinand.str.match(rx)]
    v, b = one_value(m)
    T[key] = v
    T[key + "_bdl"] = b
    KEYS.append(key)
t = L[L.det_id.isin(TPH_IDS)]
n_part = t.groupby("sample_col_index").det_id.nunique()
ok = n_part.index[n_part == len(TPH_IDS)]
T["TPH"] = t[t.sample_col_index.isin(ok)].groupby("sample_col_index").value_num.sum()
T["TPH_bdl"] = t[t.sample_col_index.isin(ok)].groupby("sample_col_index").below_lod.min()
KEYS.append("TPH")
part_bdl = t[t.sample_col_index.isin(ok) & t.strata.eq("MG")].groupby("sample_col_index").below_lod.agg(["min", "max"])
decide("total petroleum hydrocarbons has several printed totals", int(T.TPH.notna().sum()), "samples, all strata",
       "total = aliphatic EC5-EC44 (A073) + aromatic EC5-EC44 (A084); a part below its detection limit enters at the limit; the total is "
       "flagged below the detection limit only if both parts are",
       "choice of the two rows: folder 02 README (row A085 'Total TPH' adds fractions and subtotals together, about three times the total). "
       "A part below its limit at the limit: the rule for results below the detection limit of this folder, as in folder 07",
       "folder 02 counts a part below its limit as 0; this lowers the total of %d Made Ground samples in which one part only is below its limit"
       % int((part_bdl["min"] != part_bdl["max"]).sum()))

a5 = L[L.det_id == "A005"].set_index("sample_col_index").value_raw
T["asb_detected"] = a5.map({"Detected": 1, "Not-detected": 0})
a4 = L[L.det_id == "A004"].set_index("sample_col_index").value_raw.str.lower()
for typ in ("chrysotile", "amosite", "crocidolite", "anthophyllite"):
    T["asb_" + typ] = a4.str.contains(typ).astype(float)
    T.loc[T.asb_detected == 0, "asb_" + typ] = 0.0
a7 = L[L.det_id == "A007"].set_index("sample_col_index")
T["asb_pct"] = a7.value_num
T["asb_pct_bdl"] = a7.below_lod
decide("asbestos column mixes three kinds of information", int(T.asb_detected.notna().sum()), "samples screened, all strata",
       "split into detected (yes-no), type (one yes-no column per mineral; a sample may hold several) and quantified content (%)",
       "printed rows A004, A005, A007", "")
decide("asbestos type written inconsistently", int(a4.notna().sum()), "samples with a type entry, all strata",
       "type read by mineral name only; punctuation and 'loose fibres' wording ignored", "13 different spellings in row A004 (checks/01_record_issues.csv)")
for key, det, lab, unit in GENERAL:
    g = L[L.det_id == det].set_index("sample_col_index")
    T[key] = g.value_num
    if key == "pH":
        T["pH_unsuitable"] = g.value_raw.str.startswith("U/S").astype(int)
        decide("pH printed as 'U/S' or 'U/S*'", int(T.pH_unsuitable.sum()), "samples, all strata", "left empty and flagged", "printed text is not a measurement")
    else:
        T[key + "_bdl"] = g.below_lod
T = T.reset_index().merge(H[["hole_id", "easting", "northing", "zone", "cell_id"]], on="hole_id", how="left")
T.to_csv(os.path.join(DATA, "samples_clean.csv"), index=False)
MG = T[T.strata == "MG"].copy()
say("samples:", len(T), "; Made Ground:", len(MG), "samples in", MG.hole_id.nunique(), "holes;", MG.cell_id.nunique(), "cells")

dup = L[L.determinand.isin(L.groupby("determinand").det_id.nunique().loc[lambda s: s > 1].index)]
both = dup.groupby(["determinand", "sample_col_index"]).det_id.nunique()
decide("same determinand printed in two analytical suites", int((both > 1).sum()),
       "sample pairs of all 25 determinands, all strata; the rule acts on the 4 PAH indicators (70 pairs each)",
       "one value per sample: the highest detected value; if neither is detected, the lower detection limit",
       "highest detected value: as folder 07 (scripts/01_site_picture.py). The lower limit where neither is detected is added here (folder 07 "
       "leaves the value empty); it changes nothing for the indicators, whose two suites share one limit. Where both are detected the two "
       "printed results are the same number in all but one pair (checks/03_duplicate_analyses.csv): one analysis printed twice, not a repeat analysis",
       "")

# ---------- completeness and detection limits ----------
rows, lodrows = [], []
for key in KEYS + ["asb_detected", "asb_pct", "pH", "TOC", "moisture"]:
    x = MG[key]
    r = dict(variable=key, mg_samples=len(MG), tested=int(x.notna().sum()), not_tested=int(x.isna().sum()),
             holes_tested=int(MG[x.notna()].hole_id.nunique()), holes_total=MG.hole_id.nunique())
    if key + "_bdl" in MG:
        b = MG[key + "_bdl"]
        r["detected"] = int((b == 0).sum())
        r["below_detection_limit"] = int((b == 1).sum())
        r["share_below_detection_limit"] = round(r["below_detection_limit"] / max(r["tested"], 1), 3)
        xv = x.dropna()
        bb = b.reindex(xv.index) == 1
        lr = dict(variable=key, tested=len(xv), below_detection_limit=int(bb.sum()), detection_limits_seen=";".join(str(v) for v in sorted(xv[bb].unique())))
        for name, f in (("limit", 1.0), ("half_limit", 0.5), ("zero", 0.0)):
            y = xv.where(~bb, xv * f)
            lr["median_" + name] = y.median()
            lr["mean_" + name] = round(y.mean(), 4)
        lodrows.append(lr)
    rows.append(r)
C = pd.DataFrame(rows)
C.to_csv(os.path.join(CHECKS, "03_completeness.csv"), index=False)
say("\n== completeness (Made Ground samples) ==\n" + C.to_string(index=False))
LR = pd.DataFrame(lodrows)
LR.to_csv(os.path.join(CHECKS, "03_detection_limit_rule.csv"), index=False)
say("\n== effect of the rule for results below the detection limit ==\n" + LR.to_string(index=False))
decide("result below the detection limit ('< x')", int(sum(r.get("below_detection_limit", 0) for r in rows)),
       "Made Ground samples, the 12 columns of checks/03_completeness.csv that carry a flag",
       "written as the detection limit, with a yes-no flag column beside it; counted as tested. A comparison with a criterion has to read the "
       "flag: a flagged result is not counted as above (PCB 118: the limit 0.001 mg/kg is above the criterion 0.00017 mg/kg, so its 36 flagged "
       "results cannot be judged either way)",
       "CL:AIRE 2020 PDF p.12 and p.33 (printed p.3, p.24) ask for a stated non-detect rule; PDF p.41 (printed p.32): the rule must give "
       "non-zero values so that logs can be taken. The guidance does not choose between the limit and half the limit; the limit is the choice made here",
       "half the limit (used in folder 05), zero, or empty (folder 07); medians and means under each are in checks/03_detection_limit_rule.csv. "
       "The level counts are the same under all of them")
decide("determinand not tested on a sample", int(C.not_tested.sum()), "Made Ground samples, the 14 columns of checks/03_completeness.csv "
       "(122 PCB 118; 95 asbestos content, of which 92 because the screen found none)",
       "left empty; never written as zero", "not tested is not the same as absent", "fill from other samples (not done)")

# ---------- shape of the distributions ----------
# The comparison of mean, median and upper quartile is item d of CL:AIRE 2020 Appendix B4 (PDF p.45, printed p.36) and the 0.2 rule is in
# Appendix B2-B3 (PDF p.41-42). They are reported here as a description only: the guidance assumes samples of one population at one depth,
# and the columns are pulled down by results written at the detection limit. The reason for the log scale is the skewness column.
rows = []
for key in KEYS + ["asb_pct"]:
    x = MG[key].dropna()
    ln = np.log(x)
    q3, med, mean = x.quantile(0.75), x.median(), x.mean()
    side = "mean above upper quartile (fat-tailed side)" if mean > q3 else ("mean between median and upper quartile (log-symmetric side)" if mean > med else "mean at or below median")
    rows.append(dict(variable=key, n=len(x), minimum=x.min(), median=med, upper_quartile=q3, mean=round(mean, 4), maximum=x.max(),
                     max_over_median=round(x.max() / med, 1), sliding_scale=side, ln_mean_minus_median=round(ln.mean() - ln.median(), 3),
                     ln_values_within_0p2=bool(abs(ln.mean() - ln.median()) < 0.2), skewness_raw=round(x.skew(), 2), skewness_log10=round(np.log10(x).skew(), 2)))
DT = pd.DataFrame(rows)
DT.to_csv(os.path.join(CHECKS, "03_distribution_type.csv"), index=False)
say("\n== distribution type ==\n" + DT.to_string(index=False))
decide("very high values (apparent outliers)", "", "",
       "kept; none removed. Concentrations are analysed on a log10 scale",
       "every value is a result printed in the laboratory tables, and no source used here states a rule for removing one. On a log10 scale the "
       "skewness falls from %.1f-%.1f to %.1f-%.1f (checks/03_distribution_type.csv). CL:AIRE 2020 PDF p.29 (printed p.20) advises against "
       "excluding rare high values once they are checked as correctly recorded, for log-symmetric data; that condition is met by lead only"
       % (DT.skewness_raw.min(), DT.skewness_raw.max(), DT.skewness_log10.min(), DT.skewness_log10.max()),
       "trimming or winsorising (not done). CL:AIRE 2020 PDF p.7 (printed p.iv) expects a hotspot to be treated as a separate zone; no hotspot "
       "test was run here and no zone was split")

# ---------- duplicate analyses of one sample ----------
rows = []
for name, m in dup.groupby("determinand"):
    ids = sorted(m.det_id.unique())
    if len(ids) != 2:
        continue
    a = m[m.det_id == ids[0]].set_index("sample_col_index")
    b = m[m.det_id == ids[1]].set_index("sample_col_index")
    j = a[["value_num", "below_lod", "strata"]].join(b[["value_num", "below_lod"]], rsuffix="_2", how="inner")
    if not len(j):
        continue
    bd = (j.below_lod == 0) & (j.below_lod_2 == 0)
    dlog = (np.log10(j.value_num[bd]) - np.log10(j.value_num_2[bd])).abs()
    rows.append(dict(determinand=name, suites=";".join(ids), samples_with_both=len(j), both_detected=int(bd.sum()),
                     both_below_limit=int(((j.below_lod == 1) & (j.below_lod_2 == 1)).sum()), one_detected_only=int((j.below_lod != j.below_lod_2).sum()),
                     identical_values=int((j.value_num[bd] == j.value_num_2[bd]).sum()),
                     median_abs_log10_diff=round(dlog.median(), 3) if len(dlog) else np.nan, p90_abs_log10_diff=round(dlog.quantile(0.9), 3) if len(dlog) else np.nan,
                     max_abs_log10_diff=round(dlog.max(), 3) if len(dlog) else np.nan))
DA = pd.DataFrame(rows).sort_values("both_detected", ascending=False)
DA.to_csv(os.path.join(CHECKS, "03_duplicate_analyses.csv"), index=False)
say("\n== same determinand printed in two suites ==")
say("determinands:", len(DA), "; sample pairs:", int(DA.samples_with_both.sum()), "; both detected:", int(DA.both_detected.sum()),
    "; identical:", int(DA.identical_values.sum()), "; one detected only:", int(DA.one_detected_only.sum()))

# ---------- row unit: sample -> hole -> cell ----------
Hc =MG.groupby("hole_id").agg(n_samples=("depth_m", "size"), depth_min_m=("depth_m", "min"), depth_max_m=("depth_m", "max"))
for key in KEYS + ["asb_pct", "pH", "TOC", "moisture"]:
    Hc[key] = MG.groupby("hole_id")[key].max()
    if key + "_bdl" in MG:
        Hc[key + "_bdl"] = MG.groupby("hole_id")[key + "_bdl"].min()
for c in ["asb_detected", "asb_chrysotile", "asb_amosite", "asb_crocidolite", "asb_anthophyllite"]:
    Hc[c] = MG.groupby("hole_id")[c].max()


def level(df):
    lv = pd.Series(0, index=df.index)
    for k in ("As", "Pb", "BaP"):
        lv = np.maximum(lv, np.where(df[k] >= CRIT[k]["commercial"], 2, np.where(df[k] >= CRIT[k]["POSpark"], 1, 0)))
    return pd.Series(lv, index=df.index)


Hc["level"] = level(Hc)
Hc = Hc.reset_index().merge(H[["hole_id", "easting", "northing", "zone", "cell_id"]], on="hole_id", how="left")
# black, ashy Made Ground met in the hole: Arup 2021 Figure 2, read by script 02 (a field observation, not a laboratory result)
Hc = Hc.merge(pd.read_csv(os.path.join(DATA, "black_ash_holes.csv"))[["hole_id", "black_ashy_mg"]], on="hole_id", how="left")
Hc.to_csv(os.path.join(DATA, "holes_clean.csv"), index=False)
num = [c for c in Hc.columns if c not in ("hole_id", "easting", "northing", "zone", "cell_id", "n_samples", "depth_min_m", "depth_max_m")]
Cc = Hc.groupby("cell_id").agg({**{c: ("min" if c.endswith("_bdl") else "max") for c in num}, "hole_id": lambda s: ";".join(s), "n_samples": "sum",
                                "depth_min_m": "min", "depth_max_m": "max", "zone": "first", "easting": "mean",
                                "northing": "mean"}).reset_index().rename(columns={"hole_id": "holes"})
Cc.to_csv(os.path.join(DATA, "cells_clean.csv"), index=False)
say("\nholes:", len(Hc), "; cells:", len(Cc), "; level by hole (0 low, 1 medium, 2 high):", Hc.level.value_counts().sort_index().to_dict(),
    "; by cell:", Cc.level.value_counts().sort_index().to_dict())
decide("several Made Ground samples in one hole", int((Hc.n_samples > 1).sum()), "holes", "hole value = highest value over its samples; depth range kept beside it",
       "same rule as folders 05, 06 and 07",
       "shallowest sample, or one row per depth band (effect per substance in checks/03_row_unit_effect.csv, on the level in checks/03_row_unit_level.csv)")
decide("several holes in one 5 m cell", int(len(Hc) - len(Cc)), "cells",
       "cell value = highest value over its holes; hole ids kept",
       "holes plotted at one position (checks/01_record_issues.csv): BH036 and BH036A, and three trial pits whose two sampling points share one "
       "symbol on the drawing (folder 03). Folder 05 merges the same positions")

rows = []
multi = MG[MG.hole_id.isin(Hc.hole_id[Hc.n_samples > 1])]
for key in ("As", "Pb", "BaP", "CN", "TPH"):
    thr = CRIT[key]["POSpark"] if key in ("As", "Pb", "BaP") else (CRIT[key]["Arup commercial GAC"] if key == "CN" else np.nan)
    r = dict(variable=key, holes_with_several_samples=multi.hole_id.nunique(), criterion=thr, n_compared=0, highest_is_shallowest=0, highest_is_deeper=0,
             above_only_in_deeper_sample=0, above_in_shallowest=0)
    for h, m in multi.groupby("hole_id"):
        m = m.dropna(subset=[key]).sort_values("depth_m")
        if len(m) < 2:
            continue
        r["n_compared"] += 1
        top, mx = m[key].iloc[0], m[key].max()
        r["highest_is_shallowest" if top == mx else "highest_is_deeper"] += 1
        if thr == thr:
            if top >= thr:
                r["above_in_shallowest"] += 1
            elif mx >= thr:
                r["above_only_in_deeper_sample"] += 1
    rows.append(r)
RU = pd.DataFrame(rows)
RU.to_csv(os.path.join(CHECKS, "03_row_unit_effect.csv"), index=False)
say("\n== effect of taking the highest value per hole ==\n" + RU.to_string(index=False))
first = MG.sort_values("depth_m").groupby("hole_id").first()
lv_first = level(first).reindex(Hc.hole_id).to_numpy()
RL = pd.DataFrame({"level": ["low", "medium", "high"],
                   "holes_highest_sample": [int((Hc.level == i).sum()) for i in range(3)],
                   "holes_shallowest_sample": [int((lv_first == i).sum()) for i in range(3)]})
RL.to_csv(os.path.join(CHECKS, "03_row_unit_level.csv"), index=False)
say("\n== level per hole under the two row units ==\n" + RL.to_string(index=False))

# ---------- zone summary ----------
rows = []
for z in ZONES:
    hz = Hc[Hc.zone == z]
    for key in KEYS:
        x = hz[key].dropna()
        rows.append(dict(zone=z, variable=key, holes=len(x), below_detection_limit=int((hz[key + "_bdl"] == 1).sum()), p25=x.quantile(0.25), median=x.median(),
                         p75=x.quantile(0.75), maximum=x.max(), geometric_mean=round(10 ** np.log10(x).mean(), 3)))
    rows.append(dict(zone=z, variable="asb_detected", holes=int(hz.asb_detected.notna().sum()), share_yes=round(hz.asb_detected.mean(), 3)))
    rows.append(dict(zone=z, variable="black_ashy_mg", holes=int(hz.black_ashy_mg.notna().sum()), share_yes=round(hz.black_ashy_mg.mean(), 3)))
    rows.append(dict(zone=z, variable="level", holes=len(hz), share_low=round((hz.level == 0).mean(), 3), share_medium=round((hz.level == 1).mean(), 3),
                     share_high=round((hz.level == 2).mean(), 3)))
pd.DataFrame(rows).to_csv(os.path.join(DATA, "zone_summary.csv"), index=False)

# ---------- how much two results differ, by scale (absolute difference of log10 values) ----------
# A description, not a measurement of laboratory noise. Two depths in one hole compare sample values. The three
# between-location columns compare the highest value per location (5 m cell), so holes plotted at one position are
# one location and never form a pair. The permutation test asks whether nearest locations of one zone are closer
# in value than locations of that zone paired at random (one-sided, 5,000 shuffles inside zones).
P = Cc
xy = P[["easting", "northing"]].to_numpy()
dist = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1])
same = P.zone.to_numpy()[:, None] == P.zone.to_numpy()[None, :]
iu = np.triu_indices(len(P), 1)
rows = []
for n_key, key in enumerate(("As", "Pb", "BaP", "CN", "TPH")):
    rng = np.random.default_rng([20261208, n_key])
    r = dict(variable=key, share_of_locations_below_detection_limit=round(float((P[key + "_bdl"] == 1).mean()), 3))
    w = []
    for h, m in MG.dropna(subset=[key]).groupby("hole_id"):
        v = np.log10(m[key].to_numpy())
        if len(v) > 1:
            w += [abs(v[i] - v[j]) for i in range(len(v)) for j in range(i + 1, len(v))]
    r["same_hole_two_depths"], r["n_same_hole"] = round(float(np.median(w)), 3), len(w)
    lv = np.log10(P[key].to_numpy())
    okv = ~np.isnan(lv)
    dd = np.abs(lv[:, None] - lv[None, :])
    dmask = np.where(same & okv[:, None] & okv[None, :], dist, np.inf)
    np.fill_diagonal(dmask, np.inf)
    nn = dmask.argmin(1)
    has = np.isfinite(dmask.min(1))
    pairs = {tuple(sorted((i, int(nn[i])))) for i in np.where(has)[0]}
    pi = np.array(sorted(pairs))
    obs = float(np.median(dd[pi[:, 0], pi[:, 1]]))
    r["nearest_location_same_zone"], r["n_nearest"] = round(obs, 3), len(pi)
    r["nearest_distance_median_m"] = round(float(np.median(dist[pi[:, 0], pi[:, 1]])), 1)
    valid = okv[iu[0]] & okv[iu[1]]
    sz = same[iu] & valid
    r["any_two_locations_same_zone"], r["n_same_zone"] = round(float(np.median(dd[iu][sz])), 3), int(sz.sum())
    dz = (~same[iu]) & valid
    r["two_locations_different_zones"], r["n_different_zones"] = round(float(np.median(dd[iu][dz])), 3), int(dz.sum())
    cnt = 0
    zarr = P.zone.to_numpy()
    for _ in range(5000):
        p = lv.copy()
        for z in ZONES:
            ix = np.where((zarr == z) & okv)[0]
            p[ix] = p[rng.permutation(ix)]
        if np.median(np.abs(p[pi[:, 0]] - p[pi[:, 1]])) <= obs:
            cnt += 1
    r["p_nearest_closer_than_shuffled"] = round((cnt + 1) / 5001, 4)
    tot = lv[okv]
    zmean = pd.Series(lv[okv]).groupby(zarr[okv]).transform("mean").to_numpy()
    r["share_of_log_variance_between_zones"] = round(float(((zmean - tot.mean()) ** 2).sum() / ((tot - tot.mean()) ** 2).sum()), 3)
    rows.append(r)
NS = pd.DataFrame(rows)
pv = NS.p_nearest_closer_than_shuffled.to_numpy()
adj, run = np.empty(len(pv)), 1.0
for rank, i in enumerate(np.argsort(pv)[::-1]):
    run = min(run, pv[i] * len(pv) / (len(pv) - rank))
    adj[i] = run
NS["p_nearest_adjusted_over_5_variables"] = adj.round(4)
NS.to_csv(os.path.join(CHECKS, "03_noise_by_scale.csv"), index=False)
say("\n== difference between two results, by scale: median absolute difference of log10 values (0.30 = factor 2, 1.0 = factor 10) ==\n" + NS.T.to_string())
pd.DataFrame(DEC).to_csv(os.path.join(DATA, "cleaning_decisions.csv"), index=False)
say("\ncleaning decisions written:", len(DEC))
