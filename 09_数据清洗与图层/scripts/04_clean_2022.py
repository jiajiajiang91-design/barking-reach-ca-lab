"""Step 2c. Phase 2 soil samples (2022, inside the footprints of the demolished buildings) cleaned by the rules of step 2
and joined to the Phase 1 locations.

What Phase 2 adds: arsenic, lead, cyanide and four PAHs (waste classification table read in folder 02), and the asbestos
screen and the petroleum hydrocarbon totals aliphatic EC5-EC44 and aromatic EC5-EC44 (human health screening table,
Arup 2022 full report p.687-688, transcribed in data_input/phase2_asbestos_screen.csv). The hydrocarbon total is built
as in Phase 1: sum of the two totals, a part below its limit at the limit, flagged only if both parts are below.
PCB is not in either table. The single total C6-C40 of the waste table is kept in its own column and not used.
A sample of the screening table is paired with a sample of the waste table by hole, depth and the arsenic value.
The waste classification table has no stratum column. The stratum of a sample is taken from the borehole logs
(data_input/phase2_log_strata.csv, transcribed from the scanned logs of Delta-Simons 19-1616.02): the logged layer with
top <= sample depth < base; a sample at the bottom of the deepest logged layer takes that layer. Samples whose depth
lies within 0.1 m of the base of the Made Ground are listed in the log of this script. The screening table prints a
geology row of its own; the log of this script counts the samples where the two sources disagree.
Rules shared with step 2: a result below the detection limit is written at the limit with a flag; hole value = highest
value over its Made Ground samples; cell value = highest value over the holes of a cell; level from arsenic, lead and
benzo(a)pyrene against the same criteria.

Input : folder 02 phase2_soil_long.csv, phase2_samples.csv; folder 03 holes_master.csv; folder 06 grid;
        data_input/phase2_log_strata.csv, data_input/phase2_asbestos_screen.csv; data/cells_clean.csv, data/holes_clean.csv (step 2)
Output: data/phase2_samples_clean.csv (53 samples, all strata), data/phase2_holes_clean.csv (holes with a Made Ground sample),
        data/cells_all.csv (Phase 1 and Phase 2 locations with a Made Ground sample), checks/04_clean_2022_log.txt,
        checks/04_2020_vs_2022.csv
No random numbers. Run: D:/anaconda3/python.exe -X utf8 -I scripts/04_clean_2022.py
"""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, DATA, CHECKS, D_MEASURED, D_HOLES, D_GRID, CELL, ZONES, Log, criteria

say = Log("04_clean_2022_log.txt")
CRIT = criteria()
NAMES = {"arsenic": "As", "lead": "Pb", "benzo(a)pyrene": "BaP", "cyanide (total, see README)": "CN", "benzo(a)anthracene": "BaA",
         "benzo(b)fluoranthene": "BbF", "dibenz(a,h)anthracene": "DBA", "TPH C6-C40 (single total)": "TPH_C6_C40", "pH": "pH"}
SHARED = ["As", "Pb", "BaP", "CN", "BaA", "BbF", "DBA"]

L = pd.read_csv(os.path.join(D_MEASURED, "phase2_soil_long.csv"))
S = pd.read_csv(os.path.join(D_MEASURED, "phase2_samples.csv"))[["sample_ref", "hole_id", "depth_m", "moisture_pct", "classification"]]
L = L[L.plain_name.isin(NAMES)].assign(key=lambda d: d.plain_name.map(NAMES))
assert not L.duplicated(["sample_ref", "key"]).any()
T = S.set_index("sample_ref")
for k in NAMES.values():
    m = L[L.key == k].set_index("sample_ref")
    T[k] = m.value_num
    if k != "pH":
        T[k + "_bdl"] = m.below_lod
T = T.rename(columns={"moisture_pct": "moisture", "classification": "waste_classification"}).reset_index()

# asbestos screen, hydrocarbon totals and printed geology from the human health screening table
SC = pd.read_csv(os.path.join(ROOT, "data_input", "phase2_asbestos_screen.csv"), dtype=str, keep_default_na=False)
SC["d"] = pd.to_numeric(SC.depth_m, errors="coerce")
SC["ars"] = pd.to_numeric(SC.note.str.extract(r"Arsenic=<?([0-9.]+)")[0], errors="coerce")


def part(txt):
    txt = txt.strip()
    if not txt:
        return np.nan, np.nan
    return float(txt.lstrip("<")), float(txt.startswith("<"))


used, add = set(), []
for _, r in T.iterrows():
    c = SC[(SC.hole_id == r.hole_id) & ((SC.d - r.depth_m).abs() < 0.011) & (SC.ars == r.As) & ~SC.index.isin(used)]
    assert len(c) >= 1, ("no row of the screening table for", r.sample_ref)
    c = c.iloc[0]
    used.add(c.name)
    (va, ba), (vr, br) = part(c.tph_aliphatic_total_printed), part(c.tph_aromatic_total_printed)
    add.append(dict(sample_ref=r.sample_ref, TPH=va + vr, TPH_bdl=min(ba, br) if va == va and vr == vr else np.nan,
                    asb_detected={"Detected": 1.0, "Not-detected": 0.0}.get(c.asbestos_screen_printed.strip(), np.nan),
                    asb_quant_printed=c.asbestos_quant_printed, geology_printed=c.stratum_printed))
T = T.merge(pd.DataFrame(add), on="sample_ref", how="left")
say("screening table rows paired with the 53 samples:", len(used), "; rows left over (suspected ACM pieces, not soil samples):", len(SC) - len(used))

# stratum from the logs
LOG = pd.read_csv(os.path.join(ROOT, "data_input", "phase2_log_strata.csv"))
LOG["top_m"], LOG["base_m"] = pd.to_numeric(LOG.top_m, errors="coerce"), pd.to_numeric(LOG.base_m, errors="coerce")
strata, near, ash = [], [], []
for _, r in T.iterrows():
    g = LOG[LOG.hole_id == r.hole_id].sort_values("top_m")
    hit = g[(g.top_m <= r.depth_m) & (r.depth_m < g.base_m)]
    if not len(hit) and len(g) and abs(r.depth_m - g.base_m.max()) < 0.011:
        hit = g.tail(1)
    strata.append(hit.stratum.iloc[0] if len(hit) else "")
    ash.append(hit.ash_or_clinker_mentioned.iloc[0] if len(hit) else "")
    mgb = g[g.stratum == "MG"].base_m.max() if (g.stratum == "MG").any() else np.nan
    near.append(bool(abs(r.depth_m - mgb) <= 0.1) if mgb == mgb else False)
T["strata"], T["layer_mentions_ash_or_clinker"], T["within_0p1m_of_made_ground_base"] = strata, ash, near
say("Phase 2 samples:", len(T), "in", T.hole_id.nunique(), "holes; stratum from the logs:", T.strata.replace("", "no log layer").value_counts().to_dict())
if (T.strata == "").any():
    say("samples with no logged layer at their depth:", T[T.strata == ""][["sample_ref", "depth_m"]].to_dict("records"))
printed = T.geology_printed.map(lambda g: "MG" if g.startswith("MADE GROUND") else ("PEAT" if "PEAT" in g else ("ALV" if "ALLUVIUM" in g else "")))
say("stratum from the logs against the geology row printed in the screening table: %d of %d samples agree; disagree: %s"
    % (int((printed == T.strata).sum()), len(T), T[printed != T.strata][["sample_ref", "depth_m", "strata", "geology_printed"]].to_dict("records")))
say("samples within 0.1 m of the base of the Made Ground:", T[T.within_0p1m_of_made_ground_base][["sample_ref", "depth_m", "strata"]].to_dict("records"))

# position, cell, zone
H = pd.read_csv(os.path.join(D_HOLES, "holes_master.csv")).query("phase == 'P2'")[["hole_id", "easting", "northing"]]
G = pd.read_csv(os.path.join(D_GRID, "data", "grid_cells.csv"))[["cell_id", "easting", "northing", "zone"]]
key = {(round(e, 1), round(n, 1)): (c, z) for c, e, n, z in zip(G.cell_id, G.easting, G.northing, G.zone)}
ce, cn = np.floor(H.easting / CELL) * CELL + CELL / 2, np.floor(H.northing / CELL) * CELL + CELL / 2
H["cell_id"] = [key.get((round(a, 1), round(b, 1)), ("", ""))[0] for a, b in zip(ce, cn)]
H["zone"] = [key.get((round(a, 1), round(b, 1)), ("", ""))[1] for a, b in zip(ce, cn)]
T = T.merge(H, on="hole_id", how="left")
T.to_csv(os.path.join(DATA, "phase2_samples_clean.csv"), index=False)
MG = T[T.strata == "MG"]
if (MG.cell_id == "").any():
    say("Made Ground holes outside the 5 m grid (left out of the cell table):", sorted(MG.hole_id[MG.cell_id == ""].unique()))


def level(df):
    lv = np.zeros(len(df), int)
    for k in ("As", "Pb", "BaP"):
        lv = np.maximum(lv, np.where(df[k] >= CRIT[k]["commercial"], 2, np.where(df[k] >= CRIT[k]["POSpark"], 1, 0)))
    return lv


vals = SHARED + ["TPH", "pH", "moisture"]
Hc = MG.groupby("hole_id").agg(n_samples=("depth_m", "size"), depth_min_m=("depth_m", "min"), depth_max_m=("depth_m", "max"))
for k in vals:
    Hc[k] = MG.groupby("hole_id")[k].max()
    if k + "_bdl" in MG:
        Hc[k + "_bdl"] = MG.groupby("hole_id")[k + "_bdl"].min()
Hc["asb_detected"] = MG.groupby("hole_id").asb_detected.max()
Hc["ash_or_clinker_in_log"] = MG.groupby("hole_id").layer_mentions_ash_or_clinker.agg(lambda s: float((s == "yes").any()))
Hc["level"] = level(Hc)
Hc = Hc.reset_index().merge(H, on="hole_id", how="left")
Hc.to_csv(os.path.join(DATA, "phase2_holes_clean.csv"), index=False)
say("\nMade Ground: %d samples in %d holes; level by hole (0 low, 1 medium, 2 high): %s" % (len(MG), len(Hc), Hc.level.value_counts().sort_index().to_dict()))
say("holes by zone:", Hc.zone.value_counts().to_dict())
say("Made Ground samples with an asbestos screen: %d (detected %d); holes screened: %d (detected %d); samples with both hydrocarbon totals: %d (both below the limit: %d)"
    % (int(MG.asb_detected.notna().sum()), int((MG.asb_detected == 1).sum()), int(Hc.asb_detected.notna().sum()), int((Hc.asb_detected == 1).sum()),
       int(MG.TPH.notna().sum()), int((MG.TPH_bdl == 1).sum())))

# all locations
P1 = pd.read_csv(os.path.join(DATA, "cells_clean.csv")).assign(phase="P1")
P2 = Hc[Hc.cell_id != ""].rename(columns={"hole_id": "holes"}).assign(phase="P2")
A = pd.concat([P1, P2], ignore_index=True)
num = [c for c in A.columns if c not in ("cell_id", "holes", "phase", "zone", "easting", "northing", "n_samples", "depth_min_m", "depth_max_m")]
A = A.groupby("cell_id", sort=False).agg({**{c: ("min" if c.endswith("_bdl") else "max") for c in num}, "holes": ";".join, "phase": lambda s: ";".join(sorted(set(s))),
                                          "n_samples": "sum", "depth_min_m": "min", "depth_max_m": "max", "zone": "first", "easting": "mean", "northing": "mean"}).reset_index()
A["level"] = level(A)
A.to_csv(os.path.join(DATA, "cells_all.csv"), index=False)
say("\nlocations (5 m cells) with a Made Ground sample: %d (Phase 1 only %d, Phase 2 only %d, both %d)"
    % (len(A), int((A.phase == "P1").sum()), int((A.phase == "P2").sum()), int((A.phase == "P1;P2").sum())))
say("level by location:", A.level.value_counts().sort_index().to_dict(), "; by zone:", {z: int((A.zone == z).sum()) for z in ZONES})

# the two phases side by side (hole level, Made Ground)
H1 = pd.read_csv(os.path.join(DATA, "holes_clean.csv"))
rows = []
for k in SHARED:
    for name, d in (("Phase 1", H1), ("Phase 2", Hc)):
        x = d[k].dropna()
        thr = CRIT[k].get("POSpark", CRIT[k].get("Arup commercial GAC"))
        rows.append(dict(indicator=k, phase=name, holes=len(x), below_detection_limit=int((d[k + "_bdl"] == 1).sum()), median=x.median(), p75=x.quantile(0.75),
                         maximum=x.max(), criterion=thr, holes_at_or_above=int(((x >= thr) & (d.loc[x.index, k + "_bdl"] != 1)).sum())))
PC = pd.DataFrame(rows)
PC.to_csv(os.path.join(CHECKS, "04_2020_vs_2022.csv"), index=False)
say("\n== Made Ground holes, the two phases side by side (criterion: C4SL POSpark for As, Pb, BaP; Arup commercial GAC for the others) ==\n" + PC.to_string(index=False))

# ---------- depth-stratified Made Ground horizons (unmixing 0-1.0 m platform fill vs >1.0 m buried fill) ----------
P1_mg = pd.read_csv(os.path.join(DATA, "samples_clean.csv")).query("strata == 'MG'").copy()
P1_mg["phase"] = "P1"
P2_mg = MG[MG.cell_id != ""].copy()
P2_mg["phase"] = "P2"
H_COLS = ["hole_id", "cell_id", "phase", "zone", "easting", "northing", "depth_m",
          "As", "As_bdl", "Pb", "Pb_bdl", "BaP", "BaP_bdl", "CN", "CN_bdl", "TPH", "TPH_bdl", "asb_detected"]
ALL_MG = pd.concat([P1_mg[H_COLS], P2_mg[H_COLS]], ignore_index=True)


def level_with_bdl(df):
    lv = np.zeros(len(df), float)
    has_all = df[["As", "Pb", "BaP"]].notna().all(axis=1)
    for k in ("As", "Pb", "BaP"):
        v = df[k].to_numpy(float)
        b = df[k + "_bdl"].to_numpy(float) == 1.0
        ok = ~np.isnan(v) & ~b
        lv = np.maximum(lv, np.where(ok & (v >= CRIT[k]["commercial"]), 2.0, np.where(ok & (v >= CRIT[k]["POSpark"]), 1.0, 0.0)))
    # If any measured metal already exceeds POSpark/commercial, record that exceedance; only mark NaN when lv == 0 and a metal is missing
    return np.where((lv > 0) | has_all, lv, np.nan)


# Verify zero BDL > detected inversions across all 208 Made Ground samples before horizon aggregation
for _k in ("As", "Pb", "BaP", "CN", "TPH"):
    _sub_k = ALL_MG[["cell_id", _k, _k + "_bdl"]].dropna()
    _det_max = _sub_k[_sub_k[_k + "_bdl"] == 0].groupby("cell_id")[_k].max()
    _bdl_max = _sub_k[_sub_k[_k + "_bdl"] == 1].groupby("cell_id")[_k].max()
    _common = _det_max.index.intersection(_bdl_max.index)
    assert not (_bdl_max[_common] > _det_max[_common]).any(), f"Elevated BDL inversion in {_k}"


HORIZON_SPECS = [
    ("cover_0_0p6m", ALL_MG.depth_m <= 0.6),
    ("shallow_0_1m", ALL_MG.depth_m <= 1.0),
    ("deep_gt_1m", ALL_MG.depth_m > 1.0),
    ("all_depths", ALL_MG.depth_m >= 0.0),
]
h_tables, h_summ = [], []
for hname, hmask in HORIZON_SPECS:
    sub = ALL_MG[hmask].copy()
    g = sub.groupby("cell_id", sort=False).agg(
        holes=("hole_id", lambda s: ";".join(dict.fromkeys(s))),
        phase=("phase", lambda s: ";".join(sorted(set(s)))),
        zone=("zone", "first"),
        easting=("easting", "mean"),
        northing=("northing", "mean"),
        n_samples=("depth_m", "size"),
        depth_min_m=("depth_m", "min"),
        depth_max_m=("depth_m", "max"),
        **{c: (c, "max") for c in ("As", "Pb", "BaP", "CN", "TPH", "asb_detected")},
        **{c + "_bdl": (c + "_bdl", "min") for c in ("As", "Pb", "BaP", "CN", "TPH")},
    ).reset_index()
    lv = level_with_bdl(g)
    g["level"] = lv
    g["lev_ge_medium"] = np.where(np.isnan(lv), np.nan, (lv >= 1.0).astype(float))
    g["lev_high"] = np.where(np.isnan(lv), np.nan, (lv == 2.0).astype(float))
    g.insert(0, "horizon", hname)
    h_tables.append(g)

    for zname, gz in [("Whole site", g)] + [(z, g[g.zone == z]) for z in ZONES]:
        valid_lv = gz.level.dropna()
        n_samp_z = int(sub.shape[0] if zname == "Whole site" else (sub.zone == zname).sum())
        h_summ.append(dict(
            horizon=hname,
            zone=zname,
            n_samples=n_samp_z,
            n_locations=len(gz),
            n_level_known=len(valid_lv),
            exceed_park_n=int((valid_lv >= 1).sum()),
            exceed_park_share=round(float((valid_lv >= 1).mean()), 4) if len(valid_lv) else np.nan,
            high_comm_n=int((valid_lv == 2).sum()),
            asb_screened_n=int(gz.asb_detected.notna().sum()),
            asb_detected_n=int((gz.asb_detected == 1).sum()),
            As_median=round(float(gz.As.median()), 2) if gz.As.notna().any() else np.nan,
            Pb_median=round(float(gz.Pb.median()), 2) if gz.Pb.notna().any() else np.nan,
            BaP_median=round(float(gz.BaP.median()), 3) if gz.BaP.notna().any() else np.nan,
        ))

CH_ALL = pd.concat(h_tables, ignore_index=True)
CH_ALL.to_csv(os.path.join(DATA, "cells_by_horizon.csv"), index=False)
HS_DF = pd.DataFrame(h_summ)
HS_DF.to_csv(os.path.join(CHECKS, "04_horizon_summary.csv"), index=False)
say("\n== Depth-stratified Made Ground summary (Phase 1 + Phase 2, 208 samples across 133 cells) ==\n" + HS_DF.to_string(index=False))
