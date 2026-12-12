"""Step 4, part 1: what goes into the models (including depth-stratified target horizons).

Builds, from folder 09 and folder 06 only:
  data/input_channels.csv      every layer of the catalogue, whether it is used as an input and why
  data/model_inputs.csv        one row per 5 m cell (6,843), the input channels as numbers 0-1
  data/targets.csv             the 133 sampled locations (all depths 0-12.2 m) with 5 concentrations and 3 yes-no outcomes
  data/targets_by_horizon.csv  depth-unmixed targets (`shallow_0_1m`, `deep_gt_1m`, `all_depths`) aligned to the 133 locations
  data/splits.csv              which locations are fitted, used for stopping (validation) and held out (test) in every check
  checks/01_dataset_log.txt, checks/01_settings.json

Random numbers: only the fold assignment, seed 20261208.
"""
import json
import os
import sys
import warnings
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, GroupKFold
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import D_LAYERS, D_GRID, DATA, CHECKS, CFG, SEED, ZONES, CONT, HORIZONS, Log, write_csv

say = Log("01_dataset_log.txt")
L = pd.read_csv(os.path.join(D_LAYERS, "data", "layers_cells.csv"), low_memory=False)
E = pd.read_csv(os.path.join(D_LAYERS, "data", "layers_cells_encoded.csv"), low_memory=False)
CAT = pd.read_csv(os.path.join(D_LAYERS, "data", "layer_catalogue.csv"))
A = pd.read_csv(os.path.join(D_LAYERS, "data", "cells_all.csv"))
CH_HOR = pd.read_csv(os.path.join(D_LAYERS, "data", "cells_by_horizon.csv"))
G = pd.read_csv(os.path.join(D_GRID, "data", "grid_cells.csv"))
assert (L.cell_id == E.cell_id).all() and (L.cell_id == G.cell_id).all() and A.cell_id.is_unique and A.cell_id.isin(L.cell_id).all()
at = L.cell_id.isin(A.cell_id).to_numpy()
K = CFG["min_locations_per_side"]
say("cells:", len(L), "; sampled locations:", int(at.sum()))

rows, X = [], pd.DataFrame({"cell_id": L.cell_id})


def add(channel, layer, values, included, reason, kind):
    v = np.asarray(values, float)
    rows.append(dict(channel=channel, layer=layer, label=CAT.set_index("layer").label.get(layer, layer), group=CAT.set_index("layer").group.get(layer, ""), kind=kind,
                     included=int(included), reason=reason, cells_nonzero=int((v != 0).sum()), locations_nonzero=int((v[at] != 0).sum()),
                     distinct_at_locations=int(len(np.unique(v[at])))))
    if included:
        X[channel] = v


USED_GROUPS = ["Site subdivision", "Recorded disturbance", "Ground surface"]
for _, c in CAT.iterrows():
    lay, cols = c.layer, str(c.encoded_columns).split(";")
    if c.group not in USED_GROUPS:
        why = {"Measured outcome": "this is what the models are asked to predict", "Investigation coverage": "describes where samples were taken, not the ground",
               "Earlier investigation": "values at 40 points only", "Fill material observed": "observed at the Phase 1 holes only; no value in cells without a hole"}[c.group]
        add(cols[0], lay, np.zeros(len(L)), False, why, c.kind)
        continue
    if lay == "pump_shaft_2019":
        add(cols[0], lay, E[cols[0]], False, "the 15 cells are a structure, not soil", c.kind)
        continue
    for col in cols:
        raw = E[col].to_numpy(float)
        blank = np.isnan(raw)
        v = np.where(blank, 0.0, raw)
        if c.kind in ("yes-no", "category"):
            yes, no = int((v[at] == 1).sum()), int(((v[at] == 0) & ~blank[at]).sum())
            ok = min(yes, no) >= K
            add(col, lay, v, ok, "yes at %d, no at %d sampled locations" % (yes, no) + ("" if ok else "; fewer than %d on one side" % K), c.kind)
        else:
            nb = int(blank[at].sum())
            if blank.any() and nb < K:
                v = np.where(blank, np.nanmedian(raw), raw)
                add(col, lay, v, True, "blank in %d cells (%d sampled locations), filled with the median %.4f" % (blank.sum(), nb, np.nanmedian(raw)), c.kind)
            else:
                add(col, lay, v, True, "blank in %d cells, written as 0 with a flag channel" % blank.sum() if blank.any() else "value in every cell", c.kind)
                if blank.any():
                    add(col.replace("_n", "") + "_present", lay, (~blank).astype(float), True, "1 where the layer has a value (%d of the sampled locations)" % int((~blank[at]).sum()), "flag")

ch = pd.DataFrame(rows)
write_csv(ch, "input_channels.csv")
say("layers in the catalogue:", len(CAT), "; input channels used:", int(ch.included.sum()), "from", ch[ch.included == 1].layer.nunique(), "layers")
say("layers left out:")
for _, r in ch[ch.included == 0].iterrows():
    say("   %-58s %s" % (r.channel, r.reason))
used = ch[ch.included == 1].channel.tolist()
assert X[used].notna().all().all() and X[used].min().min() >= 0 and X[used].max().max() <= 1

M = L[["cell_id", "row", "col", "easting", "northing", "zone"]].copy()
M["soil"] = (~(G.structure_2019.fillna("").astype(str).str.strip() != "")).astype(int)
M["sampled"] = at.astype(int)
M = pd.concat([M, X[used]], axis=1)
write_csv(M, "model_inputs.csv")
say("soil cells:", int(M.soil.sum()), "; structure cells:", int((M.soil == 0).sum()))

T = A[["cell_id", "holes", "phase", "zone", "easting", "northing", "level"] + CONT + [c + "_bdl" for c in CONT] + ["asb_detected"]].copy()
T["lev_ge_medium"] = (T.level >= 1).astype(int)
T["lev_high"] = (T.level == 2).astype(int)
T = T.set_index("cell_id").loc[L.cell_id[at]].reset_index()          # grid order
assert T[CONT + ["asb_detected", "level"]].notna().all().all() and (T.zone.to_numpy() == L.zone[at].to_numpy()).all()
write_csv(T, "targets.csv")
say("targets (all_depths): level", T.level.value_counts().sort_index().to_dict(), "; asbestos detected", int(T.asb_detected.sum()), "; below detection limit:",
    {c: int(T[c + "_bdl"].sum()) for c in CONT})

# Align depth-stratified target tables strictly to the same 133 grid-ordered locations
h_frames = []
h_cols = ["cell_id", "holes", "phase", "zone", "easting", "northing", "n_samples", "depth_min_m", "depth_max_m", "level"] + CONT + [c + "_bdl" for c in CONT] + ["asb_detected", "lev_ge_medium", "lev_high"]
for hname in HORIZONS:
    sub = CH_HOR[CH_HOR.horizon == hname].set_index("cell_id").reindex(T.cell_id)
    sub["zone"] = T.zone.to_numpy()
    sub["easting"] = T.easting.to_numpy()
    sub["northing"] = T.northing.to_numpy()
    sub = sub.reset_index()[h_cols]
    sub.insert(0, "horizon", hname)
    h_frames.append(sub)
    n_obs = int(sub[CONT + ["asb_detected"]].notna().any(axis=1).sum())
    n_med = int((sub.lev_ge_medium == 1).sum())
    say("horizon %-13s: %3d of %d locations sampled; medium-or-high = %2d (%.1f%% of sampled)" % (
        hname, n_obs, len(T), n_med, 100.0 * n_med / max(int(sub.lev_ge_medium.notna().sum()), 1)))
TH = pd.concat(h_frames, ignore_index=True)
write_csv(TH, "targets_by_horizon.csv")

# Verify `all_depths` in targets_by_horizon.csv matches targets.csv
th_all = TH[TH.horizon == "all_depths"].reset_index(drop=True)
for col_chk in CONT + ["asb_detected", "lev_ge_medium", "lev_high"]:
    assert np.allclose(th_all[col_chk].to_numpy(float), T[col_chk].to_numpy(float), atol=1e-6)

# ---- held-out checks (identical 133-location splits shared across all horizons: zero cross-horizon borehole leakage)
strata = (T.zone + "_" + T.lev_ge_medium.astype(str)).to_numpy()
say("strata for the folds (zone x level medium-or-high):", pd.Series(strata).value_counts().sort_index().to_dict())
warnings.filterwarnings("ignore", message="The least populated class")
out = []


def roles(test_idx, scheme, rep, fold):
    """The locations outside the test fold are split again 4:1 into fitting and validation (first of five stratified parts)."""
    rest = np.setdiff1d(np.arange(len(T)), test_idx)
    inner = StratifiedKFold(5, shuffle=True, random_state=SEED + 100 * rep + fold)
    _, v = next(inner.split(rest, strata[rest]))
    val = rest[v]
    for i in range(len(T)):
        out.append(dict(scheme=scheme, repeat=rep, fold=fold, cell_id=T.cell_id[i], role="test" if i in set(test_idx) else "validation" if i in set(val) else "fit"))


for rep in range(1, CFG["n_repeats"] + 1):
    for fold, (_, te) in enumerate(StratifiedKFold(CFG["n_folds"], shuffle=True, random_state=SEED + rep).split(T, strata), 1):
        roles(te, "random", rep, fold)
B = CFG["block_m"]
block = (np.floor(T.easting / B).astype(int).astype(str) + "_" + np.floor(T.northing / B).astype(int).astype(str)).to_numpy()
for fold, (_, te) in enumerate(GroupKFold(CFG["n_folds"]).split(T, groups=block), 1):
    roles(te, "block", 1, fold)
S = pd.DataFrame(out)
S["block"] = S.cell_id.map(dict(zip(T.cell_id, block)))
write_csv(S, "splits.csv")
say("blocks of %d m with a sampled location: %d" % (B, len(set(block))))
for (sc, rep, fold), d in S.groupby(["scheme", "repeat", "fold"]):
    t = T.set_index("cell_id").loc[d[d.role == "test"].cell_id]
    say("   %-6s repeat %d fold %d: fit %3d, validation %2d, test %2d (medium or high in test %d, high %d)" % (
        sc, rep, fold, (d.role == "fit").sum(), (d.role == "validation").sum(), (d.role == "test").sum(), t.lev_ge_medium.sum(), t.lev_high.sum()))
chk = S[S.role == "test"].groupby(["scheme", "repeat"]).cell_id.agg(["count", "nunique"])
assert (chk["count"] == len(T)).all() and (chk["nunique"] == len(T)).all()
say("every location is held out exactly once in each repeat: yes")
json.dump(CFG, open(os.path.join(CHECKS, "01_settings.json"), "w"), indent=1)
