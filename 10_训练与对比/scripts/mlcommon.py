"""Shared code for folder 10: paths, settings, preset rules, Reaction-Diffusion Neural Cellular Automaton (RD-NCA), and scoring.

Reads folder 09 (cleaned locations, depth-stratified horizons, layers) and folder 06 (grid) only; never writes to them.
All settings of this folder are in CFG below and are written to checks/01_settings.json.

Fixes applied over the initial pipeline:
  1. Depth horizon support (`Site(horizon=...)`): evaluates `all_depths` (0-12.2 m), `shallow_0_1m` (0-1.0 m shallow disturbed fill),
     and `deep_gt_1m` (>1.0 m buried fill) on the exact same 133-location CV folds (strictly zero same-borehole leakage).
  2. Fair Preset-Rule Diffusion CA (`predict_rule_ca`, 0 trained weights): combines a preset archival source-hazard prior (specified
     in this study from zone + infill/fuel/excavation layers) with within-zone 8-neighbour diffusion and soft borehole clamping;
     retains old 1-NN Voronoi copying as `predict_voronoi_1nn`.
  3. Reaction-Diffusion NCA (`NCA`, 732 weights): exact zero-row-sum graph Laplacian L = A - I + Sobel directional differences
     (Gx, Gy), non-zero borehole seed initialization S0, learnable per-channel diffusion rate and seed retention gate, and
     step-scaled bounded updates (+/-4 SD / logit range over T steps).
"""
import os
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"                      # one thread per process: deterministic arithmetic order on every run
import zlib
import numpy as np
import pandas as pd
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
D_LAYERS = os.path.join(BASE, "09_数据清洗与图层")
D_GRID = os.path.join(BASE, "06_网格与起始状态")
DATA, CHECKS, FIGS = (os.path.join(ROOT, d) for d in ("data", "checks", "figures"))
MODELS = os.path.join(DATA, "models")
for p in (DATA, CHECKS, FIGS, MODELS):
    os.makedirs(p, exist_ok=True)

SEED = 20261208
CONT = ["As", "Pb", "CN", "BaP", "TPH"]                       # log10 mg/kg
BIN = ["asb_detected", "lev_ge_medium", "lev_high"]            # yes-no
TARGETS = CONT + BIN
NT, NC = len(TARGETS), len(CONT)
ZONES = ["North", "Central", "Texaco", "Breach"]
HORIZONS = ["all_depths", "shallow_0_1m", "deep_gt_1m"]

CFG = dict(
    n_repeats=3, n_folds=5, block_m=100,                       # checks on held-out locations
    min_locations_per_side=3,                                  # same threshold as folder 09 step 3
    state=8, proj=6, hidden=12, steps=16, step_scale=4.0,      # Reaction-Diffusion NCA (732 weights)
    lr=3e-3, weight_decay=2e-3, clip=1.0, max_iter=350, eval_every=10, patience=80, hide_frac=0.3, n_init=3, n_init_final=5,
    rule_steps=24, rule_alpha=0.50, rule_beta=0.15, rule_clamp=0.70,   # preset-rule diffusion CA (0 trained weights)
    rf_trees=500, rf_min_leaf=5,                               # random forest
)
METHODS = ["site", "zone", "zone_infill", "voronoi_1nn", "rule_ca", "rf", "nca", "nca_layers", "nca_seeds"]


class Log:
    def __init__(self, name):
        self.f = open(os.path.join(CHECKS, name), "w", encoding="utf-8")

    def __call__(self, *a):
        s = " ".join(str(x) for x in a)
        print(s, flush=True)
        self.f.write(s + "\n")
        self.f.flush()


def rng_for(*key):
    """A separate random stream for every named use, so adding one use does not change another."""
    return np.random.default_rng([SEED, zlib.crc32("|".join(str(k) for k in key).encode())])


def write_csv(df, name, folder=None):
    df.to_csv(os.path.join(folder or DATA, name), index=False, float_format="%.6g", lineterminator="\n")


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def nca_weight_count(n_x, cfg=CFG):
    cs, proj, h = cfg["state"], cfg["proj"], cfg["hidden"]
    d_in = 4 * cs + proj
    return n_x * proj + proj + d_in * h + h + h * cs + cs + 2 * cs


# ---------------------------------------------------------------- data & spatial operators

class Site:
    """Cells, input channels, sampled locations (for a chosen depth horizon) and local 8-neighbour operators."""

    def __init__(self, horizon="all_depths"):
        self.horizon = horizon
        m = pd.read_csv(os.path.join(DATA, "model_inputs.csv"))
        self.cells = m
        ch = pd.read_csv(os.path.join(DATA, "input_channels.csv"))
        self.channels = ch[ch.included == 1].channel.tolist()
        self.variable_of = dict(zip(ch.channel, ch.layer))
        self.X = m[self.channels].to_numpy(np.float32)
        self.n = len(m)
        self.zone = m.zone.map({z: i for i, z in enumerate(ZONES)}).to_numpy()
        self.soil = m.soil.to_numpy() == 1

        t = pd.read_csv(os.path.join(DATA, "targets.csv"))
        self.loc = t
        row_of = pd.Series(np.arange(self.n), index=m.cell_id)
        self.loc_rows = row_of[t.cell_id].to_numpy()
        assert len(np.unique(self.loc_rows)) == len(self.loc_rows), "Duplicate cell_id in sampled locations"
        self.loc_zone = self.zone[self.loc_rows]

        if horizon == "all_depths":
            tf = t
        else:
            th = pd.read_csv(os.path.join(DATA, "targets_by_horizon.csv"))
            tf = th[th.horizon == horizon].set_index("cell_id").reindex(t.cell_id).reset_index()
        self.Y = np.column_stack([np.log10(tf[c].to_numpy(float)) for c in CONT] + [tf[b].to_numpy(float) for b in BIN])

        # 8-neighbour table, zero-row-sum Laplacian L = A - I, and Sobel directional difference operators Gx, Gy
        r, c = m.row.to_numpy(), m.col.to_numpy()
        self.r, self.c = r - r.min(), c - c.min()
        self.shape = (self.r.max() + 1, self.c.max() + 1)
        idx = np.full(self.shape, -1)
        idx[self.r, self.c] = np.arange(self.n)
        self.idx = idx
        rows, cols, dx_w, dy_w = [], [], [], []
        p = np.pad(idx, 1, constant_values=-1)
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nb = p[self.r + 1 + dr, self.c + 1 + dc]
                ok = nb >= 0
                src_r = np.arange(self.n)[ok]
                dst_c = nb[ok]
                rows.append(src_r)
                cols.append(dst_c)
                w_orth = 2.0 if (dr == 0 or dc == 0) else 1.0
                dx_w.append(np.full(len(src_r), dc * w_orth / 8.0, np.float32))
                dy_w.append(np.full(len(src_r), dr * w_orth / 8.0, np.float32))        # row increases northward in grid_cells.csv
        rows, cols = np.concatenate(rows), np.concatenate(cols)
        self.nb_rows, self.nb_cols = rows, cols

        A_raw = sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(self.n, self.n))
        deg = np.asarray(A_raw.sum(1)).ravel()
        self.A = (sp.diags((1.0 / np.maximum(deg, 1)).astype(np.float32)) @ A_raw).tocsr().astype(np.float32)
        self.AT = self.A.T.tocsr()

        # Exact zero-row-sum graph Laplacian: L @ S = A @ S - S (where deg > 0)
        self.L = (self.A - sp.diags((deg > 0).astype(np.float32))).tocsr().astype(np.float32)
        self.LT = self.L.T.tocsr()

        Gx_off = sp.csr_matrix((np.concatenate(dx_w), (rows, cols)), shape=(self.n, self.n))
        Gy_off = sp.csr_matrix((np.concatenate(dy_w), (rows, cols)), shape=(self.n, self.n))
        self.Gx = (Gx_off - sp.diags(np.asarray(Gx_off.sum(1)).ravel().astype(np.float32))).tocsr().astype(np.float32)
        self.Gy = (Gy_off - sp.diags(np.asarray(Gy_off.sum(1)).ravel().astype(np.float32))).tocsr().astype(np.float32)
        self.GxT = self.Gx.T.tocsr()
        self.GyT = self.Gy.T.tocsr()
        self.Z_sp = sp.csr_matrix((self.n, self.n), dtype=np.float32)

        # Same-zone neighbour operator & preset archival source-hazard index (0 trained weights) for Rule-CA
        same = self.zone[rows] == self.zone[cols]
        Az_raw = sp.csr_matrix((np.ones(same.sum(), np.float32), (rows[same], cols[same])), shape=(self.n, self.n))
        deg_z = np.asarray(Az_raw.sum(1)).ravel()
        self.Az = (sp.diags(np.where(deg_z > 0, 1.0 / np.maximum(deg_z, 1), 0.0).astype(np.float32)) @ Az_raw).tocsr().astype(np.float32)
        self.has_nb_z = (deg_z > 0).astype(np.float32)[:, None]
        self.rebuild_hazard_index()

    def rebuild_hazard_index(self):
        # Preset recorded source-hazard layers specified in this study (infilled water/pits, fuel/oil storage, 2-4 m deep disturbance)
        hazard_cols = [c for c in ("d6_infilled_n", "d5_fuel_oil_n", "bb_excav_2_4m_n") if c in self.channels]
        if hazard_cols:
            h_idx = [self.channels.index(c) for c in hazard_cols]
            h_raw = self.X[:, h_idx].mean(axis=1)
            self.hazard_index = (h_raw / max(float(h_raw.max()), 1e-6)).astype(np.float32)
        else:
            self.hazard_index = np.zeros(self.n, np.float32)

    def switch_off_neighbours(self):
        self.A = self.Z_sp
        self.AT = self.Z_sp
        self.L = self.Z_sp
        self.LT = self.Z_sp
        self.Gx = self.Z_sp
        self.GxT = self.Z_sp
        self.Gy = self.Z_sp
        self.GyT = self.Z_sp

    def splits(self):
        s = pd.read_csv(os.path.join(DATA, "splits.csv"))
        pos = pd.Series(np.arange(len(self.loc)), index=self.loc.cell_id)
        out = []
        for (scheme, rep, fold), d in s.groupby(["scheme", "repeat", "fold"], sort=True):
            p = pos[d.cell_id].to_numpy()
            role = d.role.to_numpy()
            out.append(dict(scheme=scheme, repeat=int(rep), fold=int(fold),
                            fit=np.sort(p[role == "fit"]), val=np.sort(p[role == "validation"]), test=np.sort(p[role == "test"])))
        return out


# ---------------------------------------------------------------- preset rules

def predict_site(site, train):
    """No spatial information: median (concentrations) or proportion (yes-no) over the valid training locations."""
    vc = np.nanmedian(site.Y[train, :NC], axis=0)
    vb = np.nanmean(site.Y[train, NC:], axis=0)
    return np.tile(np.concatenate([vc, vb]), (site.n, 1))


def predict_zone(site, train):
    """Preset rule 1: every cell takes the statistic of the valid training locations of its zone (fallback to site value)."""
    base = predict_site(site, train)[0]
    out = np.tile(base, (site.n, 1))
    for z in range(len(ZONES)):
        k = train[site.loc_zone[train] == z]
        if len(k) == 0:
            continue
        vc = np.array([np.nanmedian(site.Y[k, j]) if np.isfinite(site.Y[k, j]).any() else base[j] for j in range(NC)])
        vb = np.array([np.nanmean(site.Y[k, NC + j]) if np.isfinite(site.Y[k, NC + j]).any() else base[NC + j] for j in range(NT - NC)])
        out[site.zone == z] = np.concatenate([vc, vb])
    return out


def predict_zone_infill(site, train):
    """Two-variable discrete lookup table: statistic of valid training locations sharing (zone, infilled_land), fallback to zone value."""
    out = predict_zone(site, train)
    if "d6_infilled_n" not in site.channels or "d6_infilled_n" not in site.cells.columns:
        return out
    inf_all = site.cells["d6_infilled_n"].to_numpy()
    inf_loc = inf_all[site.loc_rows]
    for z in range(len(ZONES)):
        for b in (0.0, 1.0):
            k = train[(site.loc_zone[train] == z) & (inf_loc[train] == b)]
            if len(k) == 0:
                continue
            mask = (site.zone == z) & (inf_all == b)
            for j in range(NC):
                ok = np.isfinite(site.Y[k, j])
                if ok.any():
                    out[mask, j] = np.median(site.Y[k[ok], j])
            for j in range(NT - NC):
                ok = np.isfinite(site.Y[k, NC + j])
                if ok.any():
                    out[mask, NC + j] = np.mean(site.Y[k[ok], NC + j])
    return out


def rule_ca_sources(site, train, return_steps=False):
    """Legacy 1-NN Voronoi cellular automaton (kept for reference comparison against `predict_rule_ca`)."""
    valid_tr = train[np.isfinite(site.Y[train]).any(axis=1)] if len(train) else train
    src = np.full(site.n, -1)
    src[site.loc_rows[valid_tr]] = valid_tr
    d2 = np.full(site.n, np.inf)
    d2[site.loc_rows[valid_tr]] = 0.0
    lr, lc = site.r[site.loc_rows], site.c[site.loc_rows]
    same = site.zone[site.nb_rows] == site.zone[site.nb_cols]
    a, b = site.nb_rows[same], site.nb_cols[same]
    history = [src.copy()]
    steps = 0
    while True:
        cand = src[b]
        ok = cand >= 0
        cd = np.full(len(a), np.inf)
        cd[ok] = (site.r[a[ok]] - lr[cand[ok]]) ** 2 + (site.c[a[ok]] - lc[cand[ok]]) ** 2
        order = np.lexsort((cand, cd, a))
        first = np.ones(len(a), bool)
        first[1:] = a[order][1:] != a[order][:-1]
        aa, cc, dd = a[order][first], cand[order][first], cd[order][first]
        better = (dd < d2[aa]) | ((dd == d2[aa]) & (cc >= 0) & (cc < src[aa]))
        if not better.any():
            break
        src[aa[better]], d2[aa[better]] = cc[better], dd[better]
        steps += 1
        if return_steps:
            history.append(src.copy())
    return (src, steps, history) if return_steps else src


def predict_voronoi_1nn(site, train):
    """Legacy 1-NN Voronoi copying within zone (0 archival layers, variance-doubling baseline)."""
    out = predict_zone(site, train)
    for j in range(NT):
        valid_tr = train[np.isfinite(site.Y[train, j])]
        if len(valid_tr) == 0:
            continue
        lr, lc = site.r[site.loc_rows[valid_tr]], site.c[site.loc_rows[valid_tr]]
        d = (site.r[:, None] - lr[None, :]) ** 2.0 + (site.c[:, None] - lc[None, :]) ** 2.0
        d[site.zone[:, None] != site.loc_zone[valid_tr][None, :]] = np.inf
        best = d.argmin(1)
        reachable = np.isfinite(d.min(1))
        out[reachable, j] = site.Y[valid_tr[best[reachable]], j]
    return out


def nearest_in_zone_direct(site, train):
    """Straight-line nearest training location of the same zone, for checking `rule_ca_sources`."""
    valid_tr = train[np.isfinite(site.Y[train]).any(axis=1)] if len(train) else train
    lr, lc = site.r[site.loc_rows[valid_tr]], site.c[site.loc_rows[valid_tr]]
    d = (site.r[:, None] - lr[None, :]) ** 2.0 + (site.c[:, None] - lc[None, :]) ** 2.0
    d[site.zone[:, None] != site.loc_zone[valid_tr][None, :]] = np.inf
    return valid_tr[d.argmin(1)], np.sqrt(d.min(1)) * 5.0


def predict_rule_ca(site, train, cfg=CFG, return_steps=False):
    """Preset-Rule Diffusion CA (0 trained weights):
    Combines an equal-weight archival source-hazard prior field P (specified in this study) with iterative 8-neighbour diffusion within zone
    and soft clamping at measured training boreholes. No parameters are fitted on X -> Y.
    """
    z_base = predict_zone(site, train)
    iqr_c = np.array([
        (np.nanpercentile(site.Y[train, j], 75) - np.nanpercentile(site.Y[train, j], 25)) if np.isfinite(site.Y[train, j]).sum() >= 4 else 0.0
        for j in range(NC)
    ])
    p_b = np.clip(np.nanmean(site.Y[train, NC:], axis=0), 0.01, 0.99)
    sd_b = np.sqrt(np.clip(p_b * (1.0 - p_b), 0.01, 0.25))
    # Centre preset archival hazard index within each zone so zone baseline statistics `z_base` are preserved
    h_centered = np.zeros(site.n, np.float64)
    for z in range(len(ZONES)):
        mz = site.zone == z
        if mz.any():
            h_centered[mz] = site.hazard_index[mz] - site.hazard_index[mz].mean()
    h_centered = h_centered[:, None]

    P = z_base.copy()
    P[:, :NC] = z_base[:, :NC] + 0.5 * h_centered * iqr_c[None, :]
    P[:, NC:] = np.clip(z_base[:, NC:] + 0.5 * h_centered * sd_b[None, :], 0.0, 1.0)

    S = P.copy()
    seed_rows = site.loc_rows[train]
    seed_vals = site.Y[train]
    seed_valid = np.isfinite(seed_vals)
    for idx_k, r_i in enumerate(seed_rows):
        ok = seed_valid[idx_k]
        S[r_i, ok] = seed_vals[idx_k, ok]

    steps = int(cfg.get("rule_steps", 24))
    alpha = float(cfg.get("rule_alpha", 0.50))
    beta = float(cfg.get("rule_beta", 0.15))
    clamp = float(cfg.get("rule_clamp", 0.70))
    history = [S.copy()] if return_steps else None

    for _ in range(steps):
        nb_mean = site.Az @ S
        nb_mean = np.where(site.has_nb_z > 0, nb_mean, S)
        S = (1.0 - alpha - beta) * S + alpha * nb_mean + beta * P
        for idx_k, r_i in enumerate(seed_rows):
            ok = seed_valid[idx_k]
            S[r_i, ok] = (1.0 - clamp) * S[r_i, ok] + clamp * seed_vals[idx_k, ok]
        S[:, NC:] = np.clip(S[:, NC:], 0.0, 1.0)
        if return_steps:
            history.append(S.copy())

    return (S, steps, history) if return_steps else S


# ---------------------------------------------------------------- Reaction-Diffusion Neural Cellular Automaton

class Scaler:
    """Standardises log10 concentrations and records training base-rate log-odds using training locations only."""

    def __init__(self, Y, train):
        Yt = Y[train, :NC]
        self.mu = np.nanmean(Yt, axis=0)
        sd = np.nanstd(Yt, axis=0)
        self.sd = np.where(np.isfinite(sd) & (sd > 1e-6), sd, 1.0)
        Yb = Y[train, NC:]
        p_base = np.nanmean(Yb, axis=0)
        p_base = np.where(np.isfinite(p_base), np.clip(p_base, 1e-3, 1.0 - 1e-3), 0.5)
        self.logit_base = np.log(p_base / (1.0 - p_base))

    def z(self, Y):
        out = Y.copy()
        out[:, :NC] = (Y[:, :NC] - self.mu) / self.sd
        return out

    def back(self, O):
        """State read-out -> log10 concentrations and probabilities."""
        out = np.asarray(O[:, :NT], np.float64).copy()
        out[:, :NC] = out[:, :NC] * self.sd + self.mu
        out[:, NC:] = sigmoid(out[:, NC:] + self.logit_base[None, :])
        return out


class NCA:
    """Strictly local 8-neighbour Reaction-Diffusion Neural Cellular Automaton (RD-NCA).

    Perception per cell: [S (cs), L@S (cs), Gx@S (cs), Gy@S (cs), tanh(X@Wx + bx) (proj)].
    Update per step:
      D      = S + sigmoid(a_diff) * (L @ S)
      U      = tanh(ReLU(Perception @ W1 + b1) @ W2 + b2)
      S_pre  = D + (step_scale / steps) * U
      S_next = (1 - mask * sigmoid(a_keep)) * S_pre + (mask * sigmoid(a_keep)) * S0
    """

    def __init__(self, n_x, cfg, rng, dtype=np.float32):
        cs, proj, h = cfg["state"], cfg.get("proj", 6), cfg["hidden"]
        self.cs, self.proj, self.hidden, self.steps = cs, proj, h, cfg["steps"]
        self.step_scale = float(cfg.get("step_scale", 4.0))
        self.dtype = dtype
        d_in = 4 * cs + proj
        self.p = dict(
            Wx=(rng.standard_normal((n_x, proj)) * np.sqrt(1.0 / max(n_x, 1))).astype(dtype),
            bx=np.zeros(proj, dtype),
            W1=(rng.standard_normal((d_in, h)) * np.sqrt(2.0 / d_in)).astype(dtype),
            b1=np.zeros(h, dtype),
            W2=(rng.standard_normal((h, cs)) * 0.05).astype(dtype),
            b2=np.zeros(cs, dtype),
            a_diff=np.full(cs, -0.5, dtype),
            a_keep=np.zeros(cs, dtype),
        )

    def forward(self, X, S0, mask, L, Gx, Gy, cache=False, trace=False):
        p, cs, T = self.p, self.cs, self.steps
        dt = self.dtype(self.step_scale / T)
        Xp = np.tanh(X @ p["Wx"] + p["bx"])
        base = Xp @ p["W1"][4 * cs:] + p["b1"]
        alpha = sigmoid(p["a_diff"]).astype(self.dtype)
        gamma = sigmoid(p["a_keep"]).astype(self.dtype)
        m_gamma = mask * gamma[None, :]
        W1_p = p["W1"][:4 * cs]

        S = S0.copy()
        store = []
        states = [S.copy()] if trace else None
        for _ in range(T):
            Lap = L @ S
            Dx = Gx @ S
            Dy = Gy @ S
            D = S + alpha[None, :] * Lap
            P_cat = np.concatenate((S, Lap, Dx, Dy), axis=1)
            Z1 = P_cat @ W1_p + base
            H = np.maximum(Z1, 0.0)
            U = np.tanh(H @ p["W2"] + p["b2"])
            S_pre = D + dt * U
            S_next = (1.0 - m_gamma) * S_pre + m_gamma * S0
            if cache:
                store.append((P_cat, Lap, Z1 > 0.0, H, U, S_pre))
            S = S_next
            if trace:
                states.append(S.copy())
        return (S, states) if trace else (S, (store, Xp, alpha, gamma, m_gamma))

    def backward(self, G, X, S0, mask, LT, GxT, GyT, aux):
        store, Xp, alpha, gamma, m_gamma = aux
        p, cs, T = self.p, self.cs, self.steps
        dt = self.dtype(self.step_scale / T)
        g = {k: np.zeros_like(v) for k, v in p.items()}
        d_base = np.zeros((X.shape[0], self.hidden), self.dtype)
        W1_pT = p["W1"][:4 * cs].T

        for P_cat, Lap, relu_mask, H, U, S_pre in reversed(store):
            g_m_gamma = G * (S0 - S_pre)
            g["a_keep"] += (g_m_gamma * mask).sum(axis=0) * gamma * (1.0 - gamma)
            G_pre = G * (1.0 - m_gamma)

            dU = (G_pre * dt) * (1.0 - U * U)
            g["W2"] += H.T @ dU
            g["b2"] += dU.sum(axis=0)
            dH = (dU @ p["W2"].T) * relu_mask
            d_base += dH

            g["W1"][:4 * cs] += P_cat.T @ dH
            dP = dH @ W1_pT

            g["a_diff"] += (G_pre * Lap).sum(axis=0) * alpha * (1.0 - alpha)

            G_S = G_pre + dP[:, :cs]
            G_Lap = G_pre * alpha[None, :] + dP[:, cs:2 * cs]
            G_Dx = dP[:, 2 * cs:3 * cs]
            G_Dy = dP[:, 3 * cs:4 * cs]

            G = G_S + (LT @ G_Lap) + (GxT @ G_Dx) + (GyT @ G_Dy)

        g["W1"][4 * cs:] = Xp.T @ d_base
        g["b1"] = d_base.sum(axis=0)
        dXp = (d_base @ p["W1"][4 * cs:].T) * (1.0 - Xp * Xp)
        g["Wx"] = X.T @ dXp
        g["bx"] = dXp.sum(axis=0)
        return g


def make_seed_field(site, Yz, seeds, cs, use_seeds=True, dtype=np.float32, logit_base=None):
    """Initial cellular state S0 and valid-measurement mask at shown seed locations."""
    S0 = np.zeros((site.n, cs), dtype)
    mask = np.zeros((site.n, cs), dtype)
    if use_seeds and len(seeds):
        rows = site.loc_rows[seeds]
        vals = Yz[seeds]
        valid = np.isfinite(vals)
        lb_off = np.zeros(NT - NC, np.float64) if logit_base is None else np.asarray(logit_base, np.float64)
        # Keep negative seeds strictly negative (-2.2 below logit_base) and positive seeds strictly positive (+1.5..+4.5 above background)
        b_target = np.where(vals[:, NC:] == 1.0, np.clip(2.2 - lb_off[None, :], 1.5, 4.5), -2.2)
        full_v = np.hstack([np.where(valid[:, :NC], vals[:, :NC], 0.0),
                            np.where(valid[:, NC:], b_target, 0.0)])
        S0[rows, :NT] = full_v.astype(dtype)
        mask[rows, :NT] = valid.astype(dtype)
    return S0, mask


def loss_and_grad(O, Yz, rows, idx, n_cells, cs, want_grad=True, logit_base=None, dtype=np.float32):
    """NaN-safe MSE of the 5 standardised concentrations + mean BCE of the 3 yes-no outcomes at locations `idx`."""
    if len(idx) == 0:
        return (np.nan, np.nan, np.nan, None) if not want_grad else (0.0, 0.0, 0.0, np.zeros((n_cells, cs), dtype))
    o = O[rows[idx], :NT].astype(np.float64)
    y = Yz[idx]
    vc = np.isfinite(y[:, :NC])
    vb = np.isfinite(y[:, NC:])

    d = np.where(vc, o[:, :NC] - y[:, :NC], 0.0)
    n_c = max(int(vc.sum()), 1)
    lc = float((d ** 2).sum() / n_c) if vc.any() else 0.0

    lb_off = np.zeros(NT - NC, np.float64) if logit_base is None else np.asarray(logit_base, np.float64)
    pr = sigmoid(o[:, NC:] + lb_off[None, :])
    yb = np.where(vb, y[:, NC:], 0.0)
    ce = -(yb * np.log(pr + 1e-12) + (1.0 - yb) * np.log(1.0 - pr + 1e-12))
    n_b = max(int(vb.sum()), 1)
    lb = float(np.where(vb, ce, 0.0).sum() / n_b) if vb.any() else 0.0

    if not want_grad:
        return lc + lb, lc, lb, None
    G = np.zeros((n_cells, cs), dtype)
    if vc.any():
        G[rows[idx], :NC] = (2.0 * d / n_c).astype(dtype)
    if vb.any():
        G[rows[idx], NC:NT] = np.where(vb, (pr - yb) / n_b, 0.0).astype(dtype)
    return lc + lb, lc, lb, G


def _infer_logit_base(Yz, fit, scaler):
    if scaler is not None and hasattr(scaler, "logit_base"):
        return scaler.logit_base
    Yb = Yz[fit, NC:]
    p_b = np.nanmean(Yb, axis=0)
    p_b = np.where(np.isfinite(p_b), np.clip(p_b, 1e-3, 1.0 - 1e-3), 0.5)
    return np.log(p_b / (1.0 - p_b))


def train_nca(site, Yz, fit, val, key, cfg=CFG, use_layers=True, use_seeds=True, fixed_iters=None,
              extra=None, snapshots=None, scaler=None, exchange=True):
    """AdamW on the loss at locations hidden from the model in each iteration (30% random masking)."""
    rng = rng_for("nca", *key)
    model = NCA(site.X.shape[1], cfg, rng, dtype=np.float32)
    X = site.X if use_layers else np.zeros_like(site.X)
    L, LT = (site.L, site.LT) if exchange else (site.Z_sp, site.Z_sp)
    Gx, GxT = (site.Gx, site.GxT) if exchange else (site.Z_sp, site.Z_sp)
    Gy, GyT = (site.Gy, site.GyT) if exchange else (site.Z_sp, site.Z_sp)
    logit_base = _infer_logit_base(Yz, fit, scaler)

    fit_v = fit[np.isfinite(Yz[fit]).any(axis=1)] if len(fit) else fit
    val_v = val[np.isfinite(Yz[val]).any(axis=1)] if (val is not None and len(val)) else np.array([], int)
    extra_v = extra[np.isfinite(Yz[extra]).any(axis=1)] if (extra is not None and len(extra)) else None

    p = model.p
    m = {k: np.zeros_like(v) for k, v in p.items()}
    v = {k: np.zeros_like(v) for k, v in p.items()}
    n_hide = max(1, int(round(cfg["hide_frac"] * len(fit_v))))
    S0_eval, mask_eval = make_seed_field(site, Yz, fit_v, model.cs, use_seeds, np.float32, logit_base)
    S0_zero, mask_zero = make_seed_field(site, Yz, np.array([], int), model.cs, False, np.float32, logit_base)

    curve, best, best_iter, best_p, snaps = [], np.inf, 0, {k: a.copy() for k, a in p.items()}, {}
    n_iter = fixed_iters if fixed_iters is not None else cfg["max_iter"]

    def evaluate(it, train_loss):
        nonlocal best, best_iter, best_p
        O, _ = model.forward(X, S0_eval, mask_eval, L, Gx, Gy, cache=False)
        lv = loss_and_grad(O, Yz, site.loc_rows, val_v, site.n, model.cs, False, logit_base)[:3] if len(val_v) else (np.nan,) * 3
        le = loss_and_grad(O, Yz, site.loc_rows, extra_v, site.n, model.cs, False, logit_base)[:3] if (extra_v is not None and len(extra_v)) else (np.nan,) * 3
        curve.append((it, train_loss, *lv, *le))
        if snapshots is not None and it in snapshots:
            snaps[it] = scaler.back(O) if scaler is not None else O[:, :NT].copy()
        if len(val_v) and lv[0] < best and not frozen:
            best, best_iter, best_p = lv[0], it, {k: a.copy() for k, a in p.items()}

    frozen = False
    evaluate(0, np.nan)
    recent = []
    for it in range(1, n_iter + 1):
        if use_seeds and len(fit_v) > 2:
            perm = rng.permutation(len(fit_v))
            hidden, shown = fit_v[perm[:n_hide]], fit_v[perm[n_hide:]]
            S0, mask = make_seed_field(site, Yz, shown, model.cs, True, np.float32, logit_base)
        else:
            hidden = fit_v
            S0, mask = S0_zero, mask_zero
        O, aux = model.forward(X, S0, mask, L, Gx, Gy, cache=True)
        L_val, _, _, G = loss_and_grad(O, Yz, site.loc_rows, hidden, site.n, model.cs, True, logit_base, np.float32)
        g = model.backward(G, X, S0, mask, LT, GxT, GyT, aux)
        norm = np.sqrt(sum(float((a.astype(np.float64) ** 2).sum()) for a in g.values()))
        scale = np.float32(min(1.0, cfg["clip"] / (norm + 1e-12)))
        for k in p:
            gk = g[k] * scale
            m[k] = 0.9 * m[k] + 0.1 * gk
            v[k] = 0.999 * v[k] + 0.001 * gk * gk
            step = cfg["lr"] * (m[k] / (1.0 - 0.9 ** it)) / (np.sqrt(v[k] / (1.0 - 0.999 ** it)) + 1e-8)
            p[k] -= (step + (cfg["lr"] * cfg["weight_decay"] * p[k] if k.startswith("W") else 0.0)).astype(np.float32)
        recent.append(L_val)
        if it % cfg["eval_every"] == 0 or (snapshots is not None and it in snapshots):
            evaluate(it, float(np.mean(recent)))
            recent = []
            if fixed_iters is None and len(val_v) and (it - best_iter >= cfg["patience"]):
                frozen = True
                if snapshots is None or it >= max(snapshots):
                    break
    if fixed_iters is not None or not len(val_v):
        best_iter, best_p = n_iter, {k: a.copy() for k, a in p.items()}
    model.p = best_p
    cols = ["iteration", "loss_hidden", "loss_val", "loss_val_conc", "loss_val_yesno", "loss_test", "loss_test_conc", "loss_test_yesno"]
    return model, pd.DataFrame(curve, columns=cols), best_iter, snaps


def predict_nca(site, model, Yz, seeds, scaler, use_layers=True, use_seeds=True, X=None, trace=False, exchange=True):
    X_in = (X.astype(np.float32) if X is not None else site.X) if use_layers else np.zeros_like(site.X)
    L = site.L if exchange else site.Z_sp
    Gx = site.Gx if exchange else site.Z_sp
    Gy = site.Gy if exchange else site.Z_sp
    seeds_v = seeds[np.isfinite(Yz[seeds]).any(axis=1)] if (use_seeds and len(seeds)) else np.array([], int)
    S0, mask = make_seed_field(site, Yz, seeds_v, model.cs, use_seeds, np.float32, scaler.logit_base)
    if trace:
        _, states = model.forward(X_in, S0, mask, L, Gx, Gy, trace=True)
        return [scaler.back(s) for s in states]
    O, _ = model.forward(X_in, S0, mask, L, Gx, Gy, cache=False)
    return scaler.back(O)


def save_model(model, scaler, path):
    np.savez(path, mu=scaler.mu, sd=scaler.sd, logit_base=scaler.logit_base, **model.p)


def load_model(path, n_x, cfg=CFG):
    z = np.load(path)
    model = NCA(n_x, cfg, np.random.default_rng(0))
    model.p = {k: z[k] for k in model.p}
    sc = Scaler.__new__(Scaler)
    sc.mu, sc.sd = z["mu"], z["sd"]
    sc.logit_base = z["logit_base"] if "logit_base" in z else np.zeros(NT - NC, np.float64)
    return model, sc


# ---------------------------------------------------------------- scores

def scores(pred, truth):
    """pred, truth: (n, 8). NaN-safe MAE in log10 units for concentrations; Brier score for binary outcomes;
    level: ranked probability score = Brier(at least medium) + Brier(high)."""
    out = {}
    for i, c in enumerate(CONT):
        ok = np.isfinite(truth[:, i]) & np.isfinite(pred[:, i])
        out[c] = float(np.abs(pred[ok, i] - truth[ok, i]).mean()) if ok.any() else np.nan
    for j, b in enumerate(BIN):
        ok = np.isfinite(truth[:, NC + j]) & np.isfinite(pred[:, NC + j])
        out[b] = float(((pred[ok, NC + j] - truth[ok, NC + j]) ** 2).mean()) if ok.any() else np.nan
    out["level"] = out["lev_ge_medium"] + out["lev_high"]
    return out


SCORE_ROWS = CONT + ["asb_detected", "level"]
LABEL = {"As": "Arsenic", "Pb": "Lead", "CN": "Total cyanide", "BaP": "Benzo(a)pyrene", "TPH": "Petroleum hydrocarbons", "asb_detected": "Asbestos detected",
         "lev_ge_medium": "Level medium or high", "lev_high": "Level high", "level": "Level (low, medium, high)"}
METHOD_LABEL = {"site": "Whole-site value", "zone": "Zone value (preset)", "voronoi_1nn": "1-NN Voronoi CA (no layers)",
                "rule_ca": "Rule-based CA (preset prior + diffusion)", "rf": "Random forest",
                "nca": "Trained RD-NCA", "nca_layers": "Trained RD-NCA, layers only", "nca_seeds": "Trained RD-NCA, samples only"}
