"""Checks of the cellular automata and spatial operators before any training.

1. Spatial operators: verify zero-row-sum conservation of Laplacian L = A - I and Sobel operators Gx, Gy.
2. Trained RD-NCA: hand-written analytical gradient against finite-difference gradient in float64 across all 8 parameter tensors.
3. Preset-Rule Diffusion CA vs legacy 1-NN Voronoi CA: verify 0-weight preset bounds, step convergence, and Voronoi distance check.
Output: checks/02_checks_log.txt.  Random numbers: seed 20261208.
"""
import os
import sys
import time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlcommon import (Site, NCA, Scaler, CFG, HORIZONS, NC, Log, rng_for, make_seed_field, loss_and_grad,
                      predict_rule_ca, rule_ca_sources, nearest_in_zone_direct)

say = Log("02_checks_log.txt")
site = Site("all_depths")
say("cells", site.n, "; input channels", site.X.shape[1], "; locations", len(site.loc), "; grid", site.shape)

# 0. Spatial operator conservation checks
ones = np.ones((site.n, 1), np.float64)
lap_res = float(np.abs(site.L.astype(np.float64) @ ones).max())
gx_res = float(np.abs(site.Gx.astype(np.float64) @ ones).max())
gy_res = float(np.abs(site.Gy.astype(np.float64) @ ones).max())
say("spatial operator row-sum check (constant field residual): L=%.2e, Gx=%.2e, Gy=%.2e" % (lap_res, gx_res, gy_res))
assert max(lap_res, gx_res, gy_res) < 1e-6

# Verify horizons load cleanly with identical 133-location alignment
for h in HORIZONS:
    sh = Site(h)
    assert len(sh.loc) == len(site.loc) and (sh.loc_rows == site.loc_rows).all()
    say("horizon %-13s loaded: valid target entries = %d of %d" % (h, int(np.isfinite(sh.Y).sum()), sh.Y.size))

# 1. Analytical vs finite-difference gradient check (float64 across all 8 parameter arrays, away from ReLU(0) kink)
rng = rng_for("gradcheck")
cfg = dict(CFG, state=8, proj=4, hidden=6, steps=5)
model = NCA(site.X.shape[1], cfg, rng, dtype=np.float64)
for k in model.p:
    model.p[k] = (rng.standard_normal(model.p[k].shape) * 0.15).astype(np.float64)
L64, LT64 = site.L.astype(np.float64), site.LT.astype(np.float64)
Gx64, GxT64 = site.Gx.astype(np.float64), site.GxT.astype(np.float64)
Gy64, GyT64 = site.Gy.astype(np.float64), site.GyT.astype(np.float64)
X64 = site.X.astype(np.float64)
train = np.arange(len(site.loc))
sc = Scaler(site.Y, train)
Yz = sc.z(site.Y)
shown, hidden = train[::2], train[1::2]
S0, mask = make_seed_field(site, Yz, shown, model.cs, True, np.float64, sc.logit_base)


def loss():
    O, _ = model.forward(X64, S0, mask, L64, Gx64, Gy64, cache=False)
    return loss_and_grad(O, Yz, site.loc_rows, hidden, site.n, model.cs, False, sc.logit_base, np.float64)[0]


O, aux = model.forward(X64, S0, mask, L64, Gx64, Gy64, cache=True)
G = loss_and_grad(O, Yz, site.loc_rows, hidden, site.n, model.cs, True, sc.logit_base, np.float64)[3]
g = model.backward(G, X64, S0, mask, LT64, GxT64, GyT64, aux)
worst = 0.0
per_param = {}
for k, a in model.p.items():
    flat = a.reshape(-1)
    pw = 0.0
    for j in rng.choice(flat.size, min(40, flat.size), replace=False):
        old = flat[j]
        flat[j] = old + 3e-6
        up = loss()
        flat[j] = old - 3e-6
        dn = loss()
        flat[j] = old
        num, ana = (up - dn) / 6e-6, g[k].reshape(-1)[j]
        rel = abs(num - ana) / max(1e-6, abs(num) + abs(ana))
        pw = max(pw, rel)
        worst = max(worst, rel)
    per_param[k] = pw
say("gradient check: largest relative difference over all 8 parameter tensors: %.2e ; per tensor: %s" % (
    worst, ", ".join("%s=%.2e" % (k, v) for k, v in per_param.items())))
assert worst < 1e-4

# 2. Fair Preset-Rule Diffusion CA and legacy 1-NN Voronoi check
rc_pred, rc_steps, rc_hist = predict_rule_ca(site, train, return_steps=True)
last_delta = float(np.abs(rc_hist[-1] - rc_hist[-2]).max())
assert np.isfinite(rc_pred).all() and rc_pred[:, NC:].min() >= 0.0 and rc_pred[:, NC:].max() <= 1.0
say("preset-rule diffusion CA: %d steps (0 trained weights), final step max state change %.4f, probabilities in [%.3f, %.3f]" % (
    rc_steps, last_delta, rc_pred[:, NC:].min(), rc_pred[:, NC:].max()))

src, steps, hist = rule_ca_sources(site, train, return_steps=True)
direct, dist = nearest_in_zone_direct(site, train)
same = src == direct
dca = np.hypot(site.r - site.r[site.loc_rows[src]], site.c - site.c[site.loc_rows[src]]) * 5.0
say("legacy 1-NN Voronoi CA: steps until nothing changes %d ; cells copying straight-line nearest location of zone: %d of %d (%.1f%%)" % (
    steps, same.sum(), site.n, 100 * same.mean()))
say("distance from an unsampled cell to nearest sampled location in zone: median %.1f m, largest %.1f m" % (
    np.median(dca[site.cells.sampled == 0]), dca.max()))

# 3. Timing & parameter count of main RD-NCA
m2 = NCA(site.X.shape[1], CFG, rng, dtype=np.float32)
S0_32, mask_32 = make_seed_field(site, Yz, shown, m2.cs, True, np.float32, sc.logit_base)
t = time.time()
for _ in range(5):
    O, aux = m2.forward(site.X, S0_32, mask_32, site.L, site.Gx, site.Gy, cache=True)
    G = loss_and_grad(O, Yz, site.loc_rows, hidden, site.n, m2.cs, True, sc.logit_base, np.float32)[3]
    m2.backward(G, site.X, S0_32, mask_32, site.LT, site.GxT, site.GyT, aux)
print("seconds per iteration: %.3f" % ((time.time() - t) / 5), flush=True)
say("trained RD-NCA: weights in the update rule: %d (down from 2608 in initial model)" % sum(a.size for a in m2.p.values()))
