"""Step 3c. Is there an observable relation between each candidate variable and the measured indicators?

This is a screening step before any training. It looks at one variable at a time and only at relations that rise or
fall steadily (rank correlation). "No" in the output means that no such relation shows at this number of locations;
it does not show that a variable is useless. Nothing here is a model and nothing is predicted.

  indicator x indicator        Spearman rank correlation, hole level (highest value per hole, 121 holes)
  sample attribute x indicator Spearman, Made Ground sample level (depth, pH, organic carbon, moisture)
  layer x indicator            value of each per-cell layer against the highest value in that cell (cells with a
                               Made Ground sample of Phase 1 or Phase 2, data/cells_all.csv; holes plotted at one
                               position are one location). Black ashy Made Ground is known for Phase 1 locations
                               only. The columns
                               effect_phase1_only and n_phase1_only give the same statistic on Phase 1 locations alone:
                                 yes-no, ordered, continuous layer -> Spearman rho (signed)
                                 category layer                    -> Kruskal-Wallis eta squared (H - k + 1) / (n - k),
                                                                      or Cramer's V when the indicator is yes-no
                                                                      (unsigned, 0-1); classes with fewer than 3
                                                                      locations are left out
  p values are adjusted over the whole table of tests (Benjamini-Hochberg). The adjusted value of one test therefore
  depends on how many tests the table holds; the effect sizes do not.
  Locations of one zone share a history, so a layer that mainly separates the zones repeats the zone result. Each
  signed test is therefore repeated inside the zones: ranks are taken within each zone, divided by (n + 1) and centred,
  so that a zone weighs in proportion to its number of locations; rho is computed on the pooled values and its p value
  comes from 5,000 shuffles of the indicator within zones. Each test has its own random stream (seed 20261208 and
  a number made from the names of the variable and the indicator), so adding a layer does not change the others.
  With 5,000 shuffles a p value near 0.01 carries a standard error of about 0.0014.
  A test that cannot be run (one value only at the locations, fewer than 8 pairs, or a yes-no variable with fewer than
  3 locations on one side, the same minimum as for the classes of a category) is listed in checks/08_not_testable.csv.
Results below the detection limit enter at the detection limit and are tied with each other and with the few detected
results equal to the limit.
The p values treat locations as independent; neighbouring locations are not fully independent, and the sample-level
tests treat 167 samples as independent although 78 of them come from 32 holes. The p values are a screening aid.
The level is computed from arsenic, lead and benzo(a)pyrene, so its relation with those three is by construction.

Input : data/holes_clean.csv, data/samples_clean.csv, data/cells_all.csv, data/layers_cells.csv, data/layers_cells_encoded.csv, data/layer_catalogue.csv
        (signed tests use the 0-1 value of a layer; the scaling keeps the order, so rho is the same as on the raw value)
Output: checks/08_indicator_correlation.csv, checks/08_associations.csv, checks/08_not_testable.csv, checks/08_associations_log.txt
Random numbers: only the within-zone shuffles, seed 20261208. Run: D:/anaconda3/python.exe -X utf8 -I scripts/08_associations.py
"""
import os
import sys
import zlib
import numpy as np
import pandas as pd
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, CHECKS, Log

say = Log("08_associations_log.txt")
Hc = pd.read_csv(os.path.join(DATA, "holes_clean.csv"))
MG = pd.read_csv(os.path.join(DATA, "samples_clean.csv")).query("strata == 'MG'")
OUT = ["As", "Pb", "BaP", "CN", "TPH", "asb_detected", "level"]
ALL = ["As", "Pb", "BaP", "BaA", "BbF", "DBA", "CN", "TPH", "PCB118", "asb_detected", "level"]
SEED = 20261208
SHUFFLES = 5000

# ---- indicator x indicator ----
rows = []
for a in ALL:
    for b in ALL:
        d = Hc[[a, b]].dropna()
        rho, p = stats.spearmanr(d[a], d[b]) if a != b else (1.0, 0.0)
        rows.append(dict(a=a, b=b, n=len(d), rho=round(float(rho), 3), p=float(p)))
IC = pd.DataFrame(rows)
IC.to_csv(os.path.join(CHECKS, "08_indicator_correlation.csv"), index=False)
say("== indicator x indicator, Spearman rho (holes) ==\n" + IC.pivot(index="a", columns="b", values="rho").loc[ALL, ALL].to_string())

# ---- explanatory variables ----
T, SKIP = [], []


def within_zone(d, rng):
    """rho on ranks taken inside each zone, divided by (n + 1) and centred; p from shuffles of y inside zones."""
    d = d[d.groupby("z").x.transform("nunique") > 1]
    if len(d) < 8 or d.y.nunique() < 2:
        return np.nan, np.nan, 0
    z = d.z.to_numpy()
    idx = [np.where(z == k)[0] for k in pd.unique(z)]

    def centred(v):
        r = np.empty(len(v))
        for i in idx:
            q = stats.rankdata(v[i]) / (len(i) + 1)
            r[i] = q - q.mean()
        return r
    rx = centred(d.x.to_numpy(float))
    y = d.y.to_numpy(float)

    def stat(v):
        ry = centred(v)
        den = np.sqrt((rx ** 2).sum() * (ry ** 2).sum())
        return (rx * ry).sum() / den if den > 0 else 0.0
    obs = stat(y)
    hit = 0
    for _ in range(SHUFFLES):
        ys = y.copy()
        for i in idx:
            ys[i] = rng.permutation(y[i])
        hit += abs(stat(ys)) >= abs(obs) - 1e-12
    return float(obs), (hit + 1) / (SHUFFLES + 1), len(d)


def spearman(x, y, name, kind, out, unit, source, zone, p1=None):
    d = pd.DataFrame({"x": np.asarray(x, float), "y": np.asarray(y, float), "z": np.asarray(zone)})
    d["p1"] = True if p1 is None else np.asarray(p1, bool)
    d = d.dropna()
    few = kind == "yes-no" and d.x.nunique() == 2 and d.x.value_counts().min() < 3
    if d.x.nunique() < 2 or d.y.nunique() < 2 or len(d) < 8 or few:
        SKIP.append(dict(variable=name, indicator=out, unit_of_analysis=unit, pairs=len(d), distinct_values_of_variable=int(d.x.nunique()),
                         reason="fewer than 8 pairs" if len(d) < 8 else ("fewer than 3 locations on one side" if few else "one value only at the sampled locations")))
        return
    rho, p = stats.spearmanr(d.x, d.y)
    wz, pz, nz = within_zone(d, np.random.default_rng([SEED, zlib.crc32((name + "|" + out).encode("utf-8"))]))
    d1 = d[d.p1]
    e1 = float(stats.spearmanr(d1.x, d1.y)[0]) if (len(d1) >= 8 and d1.x.nunique() > 1 and d1.y.nunique() > 1) else np.nan
    T.append(dict(variable=name, kind=kind, indicator=out, unit_of_analysis=unit, n=len(d), statistic="Spearman rho", effect=round(float(rho), 3), signed=True,
                  p=float(p), effect_within_zone=round(wz, 3), n_within_zone=nz, p_within_zone=pz, effect_phase1_only=round(e1, 3), n_phase1_only=len(d1),
                  yes_or_classes_at_locations=int((d.x == d.x.max()).sum()) if kind == "yes-no" else int(d.x.nunique()), source=source, groups=""))


def cat_effect(d):
    if set(d.y.unique()) <= {0, 1}:
        ct = pd.crosstab(d.g, d.y)
        chi2, p, _, _ = stats.chi2_contingency(ct, correction=False)
        return np.sqrt(chi2 / (len(d) * (min(ct.shape) - 1))), p, "Cramer's V"
    h, p = stats.kruskal(*[v.y.to_numpy() for _, v in d.groupby("g")])
    return (h - d.g.nunique() + 1) / (len(d) - d.g.nunique()), p, "Kruskal-Wallis eta squared"


def categorical(g, y, name, out, unit, source, p1):
    d = pd.DataFrame({"g": g, "y": y, "p1": np.asarray(p1, bool)}).dropna()
    cnt = d.g.value_counts()
    d = d[d.g.isin(cnt.index[cnt >= 3])]
    if d.g.nunique() < 2 or d.y.nunique() < 2:
        SKIP.append(dict(variable=name, indicator=out, unit_of_analysis=unit, pairs=len(d), distinct_values_of_variable=int(d.g.nunique()),
                         reason="one class only at the sampled locations"))
        return
    grp = "; ".join("%s=%d" % (k, v) for k, v in d.g.value_counts().items())
    eff, p, st = cat_effect(d)
    d1 = d[d.p1]
    d1 = d1[d1.g.isin(d1.g.value_counts().loc[lambda c: c >= 3].index)]
    e1 = max(cat_effect(d1)[0], 0) if (d1.g.nunique() > 1 and d1.y.nunique() > 1) else np.nan
    T.append(dict(variable=name, kind="category", indicator=out, unit_of_analysis=unit, n=len(d), statistic=st, effect=round(float(max(eff, 0)), 3), signed=False,
                  p=float(p), effect_within_zone=np.nan, n_within_zone=0, p_within_zone=np.nan, effect_phase1_only=round(float(e1), 3), n_phase1_only=len(d1),
                  yes_or_classes_at_locations=int(d.g.nunique()), source=source, groups=grp))


for a in ("depth_m", "pH", "TOC", "moisture"):
    for o in ("As", "Pb", "BaP", "CN", "TPH", "asb_detected"):
        spearman(MG[a], MG[o], a, "continuous", o, "Made Ground sample", "sample table (Arup 2021 Seg005 p.28-63)", MG.zone)

CAT = pd.read_csv(os.path.join(DATA, "layer_catalogue.csv"))
LC = pd.read_csv(os.path.join(DATA, "layers_cells.csv")).drop(columns=["row", "col", "easting", "northing"])
LN = pd.read_csv(os.path.join(DATA, "layers_cells_encoded.csv"))          # ordered layers are text in LC; their 0-1 value keeps the order
Cc = pd.read_csv(os.path.join(DATA, "cells_all.csv"))
J = Cc.merge(LC, on="cell_id", how="left", suffixes=("", "_layer")).merge(LN, on="cell_id", how="left", suffixes=("", "_enc"))
for _, q in CAT[CAT.test_against_indicators == "yes"].iterrows():
    col = q.layer + "_layer" if q.layer in Cc else q.layer
    for o in OUT:
        if q.kind == "category":
            categorical(J[col], J[o], q.layer, o, "cell with a Made Ground sample", q.source, J.phase.str.contains("P1"))
        else:
            spearman(J[q.layer + "_n"], J[o], q.layer, q.kind, o, "cell with a Made Ground sample", q.source, J.zone, J.phase.str.contains("P1"))


def bh(p):
    p = np.asarray(p, float)
    adj = np.full(len(p), np.nan)
    ok = np.where(~np.isnan(p))[0]
    run = 1.0
    for rank, i in enumerate(ok[np.argsort(p[ok])][::-1]):
        run = min(run, p[i] * len(ok) / (len(ok) - rank))
        adj[i] = run
    return adj


A = pd.DataFrame(T)
A["p_adjusted"] = bh(A.p)
A["observable_at_0p05"] = np.where(A.p_adjusted < 0.05, "yes", "no")
A["p_within_zone_adjusted"] = bh(A.p_within_zone)
A["observable_within_zone_at_0p05"] = np.where(A.p_within_zone.isna(), "", np.where(A.p_within_zone_adjusted < 0.05, "yes", "no"))
A.to_csv(os.path.join(CHECKS, "08_associations.csv"), index=False)
S = pd.DataFrame(SKIP, columns=["variable", "indicator", "unit_of_analysis", "pairs", "distinct_values_of_variable", "reason"])
S.to_csv(os.path.join(CHECKS, "08_not_testable.csv"), index=False)
say("\ntests:", len(A), "; with adjusted p < 0.05:", int((A.p_adjusted < 0.05).sum()),
    "; signed tests:", int(A.signed.sum()), "; of these also inside zones (adjusted p < 0.05):", int((A.observable_within_zone_at_0p05 == "yes").sum()))
say("not testable:", sorted(set(S.variable + " (" + S.reason + ")")))
cols = [c for c in OUT if c in A.indicator.unique()]
order = list(dict.fromkeys(A.variable))
say("\n== variable x indicator (effect; * adjusted p < 0.05) ==")
show = A.assign(cell=A.effect.map(lambda v: "%.2f" % v) + np.where(A.p_adjusted < 0.05, "*", ""))
say(show.pivot(index="variable", columns="indicator", values="cell").reindex(index=order, columns=cols).fillna("").to_string())
say("\n== the same inside zones (signed tests only; pairs counted in zones where the variable takes more than one value) ==")
sz = A[A.signed].assign(cell=lambda t: t.effect_within_zone.map(lambda v: "%.2f" % v) + np.where(t.p_within_zone_adjusted < 0.05, "*", ""))
say(sz.pivot(index="variable", columns="indicator", values="cell").reindex(index=[v for v in order if v in set(sz.variable)], columns=cols).fillna("").to_string())
say("\npairs per variable (min-max over indicators):")
for v, g in A.groupby("variable", sort=False):
    say("  %s: n %d-%d" % (v, g.n.min(), g.n.max()))
