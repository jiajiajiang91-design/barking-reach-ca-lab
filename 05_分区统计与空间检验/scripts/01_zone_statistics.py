"""Zone statistics and spatial-structure test for the Phase 1 Made Ground samples.

Answers: are exceedances grouped by Arup site zone, by proximity between holes, or both?

Inputs (read only):
  02_实测数据提取/data/phase1_soil_long.csv, phase1_samples.csv
  03_孔位定位核实/data/recovered_hole_coordinates.csv, holes_master.csv
  03_孔位定位核实/work/zones_colour_samples.csv
      (tint of Arup Drawing 50 "Site zones", Seg004 p8, sampled at each hole symbol)
Outputs (checks/):
  hole_zone.csv              zone of each Phase 1 hole
  zone_sample_stats.csv      Made Ground samples per zone: counts, exceedances, medians
  mg_points_max.csv          one row per distinct Made Ground location (max over depth)
  spatial_test.csv           leave-one-out prediction error and permutation test
  zone_statistics_log.txt    everything printed
Thresholds: C4SL POSpark As 170, Pb 1300, BaP 21 mg/kg; Arup commercial GAC total cyanide
168 mg/kg; total TPH (A073 + A084) 1000 mg/kg (WM3 0.1 % waste line); asbestos detected.
Random numbers: permutation tests only, fixed seed 20261203, 5000 permutations.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/01_zone_statistics.py
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
D_MEASURED = os.path.join(BASE, "02_实测数据提取", "data")
D_HOLES = os.path.join(BASE, "03_孔位定位核实")
OUT = os.path.join(ROOT, "checks")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "zone_statistics_log.txt"), "w", encoding="utf-8")


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.write(s + "\n")


p1 = pd.read_csv(os.path.join(D_MEASURED, "phase1_soil_long.csv"), dtype=str)
p1["v"] = pd.to_numeric(p1.value_num, errors="coerce")
p1["lod"] = p1.below_lod.astype(str) == "1"
smp = pd.read_csv(os.path.join(D_MEASURED, "phase1_samples.csv"), dtype=str)

# ---------------------------------------------------------------- 1. spacing of investigation points
say("== 1. Investigation points and spacing ==")
hm = pd.read_csv(os.path.join(D_HOLES, "data", "holes_master.csv"))
xy = hm[["easting", "northing"]].round(1).drop_duplicates().to_numpy()
dm = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1]); np.fill_diagonal(dm, np.inf)
nn = dm.min(axis=1)
say("rows in holes_master:", len(hm), hm.phase.value_counts().to_dict(), "; distinct points (0.1 m):", len(xy))
say("nearest-neighbour distance: median %.1f m, p90 %.1f m, max %.1f m" % (np.median(nn), np.percentile(nn, 90), nn.max()))

# ---------------------------------------------------------------- 2. zone of each hole
say("\n== 2. Zone of each Phase 1 hole (tint of Drawing 50) ==")
rec = pd.read_csv(os.path.join(D_HOLES, "data", "recovered_hole_coordinates.csv"))
zc = pd.read_csv(os.path.join(D_HOLES, "work", "zones_colour_samples.csv"))


def zone_of(h):
    if 60 <= h <= 100: return "North"
    if 25 <= h <= 55: return "Central"
    if 180 <= h <= 220: return "Texaco"
    if 300 <= h <= 340: return "Breach"
    return "unclassified"


zc["zone"] = zc.hue_deg.map(zone_of)
rec = rec.merge(zc[["sym_id", "zone", "hue_deg"]], on="sym_id", how="left")
rec["zone"] = rec.zone.fillna("no_tint_sample")
say(rec.groupby("zone").size().to_string())
rec[["hole_id", "sym_id", "easting", "northing", "zone", "hue_deg"]].to_csv(os.path.join(OUT, "hole_zone.csv"), index=False)

# ---------------------------------------------------------------- 3. Made Ground samples per zone
w = p1[p1.det_id.isin(["A073", "A084"])].copy()
w["val"] = np.where(w.lod, 0.0, w.v)
tph = w.pivot_table(index="sample_col_index", columns="det_id", values="val", aggfunc="first").sum(axis=1)

s2 = smp.merge(rec[["hole_id", "zone", "easting", "northing"]], on="hole_id", how="left").set_index("sample_col_index")
for k, did in [("As", "A038"), ("Pb", "A045"), ("BaP", "A030"), ("CN", "A010")]:
    d = p1[p1.det_id == did].set_index("sample_col_index")
    s2[k] = pd.Series(np.where(d.lod, d.v / 2, d.v), index=d.index)      # below LOD -> LOD/2
s2["TPH"] = tph
a5 = p1[p1.det_id == "A005"].set_index("sample_col_index").value_raw
s2["Asb"] = a5.map(lambda x: 1.0 if x == "Detected" else 0.0)
mg = s2[s2.strata == "MG"].copy()
TH = {"As": 170.0, "Pb": 1300.0, "BaP": 21.0, "CN": 168.0, "TPH": 1000.0, "Asb": 0.5}
zrows = []
for z, g in mg.groupby("zone"):
    r = dict(zone=z, n_samples=len(g), n_holes=g.hole_id.nunique())
    for k, x in TH.items():
        gg = g[k].dropna()
        r[k + "_n"] = len(gg); r[k + "_exceed"] = int((gg >= x).sum()); r[k + "_median"] = round(float(gg.median()), 2) if len(gg) else None
    zrows.append(r)
zt = pd.DataFrame(zrows)
say("\n== 3. Made Ground samples per zone ==")
say("Arup Table 31 (Seg001 p68-69) Made Ground samples: North 27, Central 52, Dagenham Breach 64, Texaco 23")
say(zt.to_string(index=False))
zt.to_csv(os.path.join(OUT, "zone_sample_stats.csv"), index=False)

# ---------------------------------------------------------------- 4. spatial structure
pts = mg.groupby([mg.easting.round(2), mg.northing.round(2)]).agg(zone=("zone", "first"), holes=("hole_id", lambda s: ";".join(sorted(set(s)))),
                                                               **{k: (k, "max") for k in TH}).reset_index()
pts.to_csv(os.path.join(OUT, "mg_points_max.csv"), index=False)
say("\n== 4. Leave-one-out prediction and permutation test ==")
say("distinct Made Ground locations:", len(pts), pts.zone.value_counts().to_dict())
rng = np.random.default_rng(20261203)
NPERM = 5000
res = []
for k, x in TH.items():
    d = pts.dropna(subset=[k]).reset_index(drop=True)
    P = d[["easting", "northing"]].to_numpy(); y = (d[k].to_numpy() >= x).astype(float); z = d.zone.to_numpy(); n = len(d)
    D = np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1]); np.fill_diagonal(D, np.inf)
    nn1 = D.argmin(axis=1)
    order = np.argsort(D, axis=1)[:, :4]
    wts = 1.0 / np.take_along_axis(D, order, axis=1) ** 2
    p_idw = (wts * y[order]).sum(axis=1) / wts.sum(axis=1)
    p_glob = (y.sum() - y) / (n - 1)
    p_zone = np.array([(y[(z == z[i])].sum() - y[i]) / max((z == z[i]).sum() - 1, 1) for i in range(n)])
    p_zidw = np.empty(n)
    for i in range(n):
        same = np.where((z == z[i]) & (np.arange(n) != i))[0]
        if len(same) == 0: p_zidw[i] = p_glob[i]; continue
        o = same[np.argsort(D[i, same])[:4]]
        ww = 1.0 / D[i, o] ** 2
        p_zidw[i] = (ww * y[o]).sum() / ww.sum()
    brier = lambda p: float(np.mean((p - y) ** 2))

    def cls(p):
        yh = (p >= 0.5).astype(float)
        return int(((yh == 1) & (y == 1)).sum()), int(((yh == 1) & (y == 0)).sum()), int(((yh == 0) & (y == 1)).sum())
    # join count: exceeding points whose nearest neighbour also exceeds
    jc = int((y * y[nn1]).sum())
    perm = np.array([(lambda yy: (yy * yy[nn1]).sum())(rng.permutation(y)) for _ in range(NPERM)])
    permz = np.empty(NPERM)
    idx_by_zone = [np.where(z == zz)[0] for zz in np.unique(z)]
    for b in range(NPERM):
        yy = y.copy()
        for ix in idx_by_zone:
            yy[ix] = rng.permutation(y[ix])
        permz[b] = (yy * yy[nn1]).sum()
    r = dict(indicator=k, threshold=x, n_points=n, n_exceed=int(y.sum()),
             **{"exceed_" + zz: "%d/%d" % (int(y[z == zz].sum()), int((z == zz).sum())) for zz in np.unique(z)},
             brier_site_rate=round(brier(p_glob), 4), brier_zone_rate=round(brier(p_zone), 4), brier_nearest=round(brier(y[nn1]), 4),
             brier_idw4=round(brier(p_idw), 4), brier_zone_idw4=round(brier(p_zidw), 4),
             nearest_TP_FP_FN="%d/%d/%d" % cls(y[nn1]), idw4_TP_FP_FN="%d/%d/%d" % cls(p_idw), zone_idw4_TP_FP_FN="%d/%d/%d" % cls(p_zidw),
             joincount_obs=jc, joincount_perm_mean=round(float(perm.mean()), 2), p_perm_site=round(float((perm >= jc).mean()), 4),
             joincount_perm_within_zone_mean=round(float(permz.mean()), 2), p_perm_within_zone=round(float((permz >= jc).mean()), 4))
    res.append(r)
    say("\n--", k, ">=", x)
    for kk, vv in r.items():
        if kk not in ("indicator", "threshold"): say("   ", kk, "=", vv)
pd.DataFrame(res).to_csv(os.path.join(OUT, "spatial_test.csv"), index=False)
LOG.close()
