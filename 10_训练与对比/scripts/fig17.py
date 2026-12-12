"""Figure 17 (step 7): fold-paired out-of-fold remediation cover evaluation across the four methods.

Reads checks/09_decision.csv, data/fold_decision_maps.npz, data/cv_predictions.csv, and data/targets.csv.
Both axes of (a)-(b) and the 15-split frequency maps of (c) come strictly from the SAME 15 cross-validation fold models,
each paired with its own 4-fold out-of-fold threshold; the spatial sum of (c) is asserted equal to (a)'s 15-split mean area.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig17.py [zh] [bare]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chainbase import *
from matplotlib.colors import LinearSegmentedColormap

FOLD_MAPS = np.load(os.path.join(DATA, "fold_decision_maps.npz"))
CVP = pd.read_csv(os.path.join(DATA, "cv_predictions.csv"))
CVP = CVP[CVP.scheme == "random"]

need_park = T.set_index("cell_id").lev_ge_medium
need_asb = ((T.lev_ge_medium == 1) | (T.asb_detected == 1)).astype(int).set_axis(T.cell_id)
NEED = {"park": need_park, "park_asb": need_asb}
for d in NEED:
    assert DECI.loc[(d, "zone", 1.0)].need_treatment == N_REPEATS * NEED[d].sum() and DECI.loc[(d, "zone", 1.0)].test_predictions == N_REPEATS * len(T)
cell_m2 = ALL_SOIL.site_ha_treated * 10000 / ALL_SOIL.site_cells_treated
m3 = ALL_SOIL.cover_soil_m3 / ALL_SOIL.site_cells_treated
assert abs(cell_m2 - 25) < 0.1 and m3 == 15
Z = DEC[DEC.method.isin(METHODS)]

H = 290
fig = new300(H)
DEFS = [("park", "a", "fig17.a"), ("park_asb", "b", "fig17.b")]
XS, WP = [1, 89], 84
ys = []
ALL_M4_ASB90 = [DECI.loc[("park_asb", m, 0.9)].site_share_of_soil for m in METHODS]
ALL_M4_PARK90_HA = [DECI.loc[("park", m, 0.9)].site_ha_treated for m in METHODS]
ALL_M4_NOMISS = [DECI.loc[(d, m, 1.0)].site_share_of_soil for d in ("park", "park_asb") for m in METHODS]

for (d, letter, key), x in zip(DEFS, XS):
    kw = dict(lo=pct(min(ALL_M4_ASB90)), hi=pct(max(ALL_M4_ASB90))) if d == "park_asb" else {}
    ys.append(heading(fig, x, 2, letter, tt(key, **kw), WP, tt("fig17.ab.need" + (".park_asb" if d == "park_asb" else ""), need=int(NEED[d].sum()), n=len(T))))
y0 = max(ys) + 2
AH = 50
JITTER = {"zone": -0.004, "rule_ca": -0.0013, "rf": 0.0013, "nca": 0.004}
for (d, letter, key), x in zip(DEFS, XS):
    ax = axmm(fig, x + 12, y0, WP - 14, AH)
    ax.axhline(ALL_SOIL.site_ha_treated, color=INK, lw=0.7, ls=(0, (3, 2)))
    ax.text(0.505, ALL_SOIL.site_ha_treated + 0.35, tt("fig17.all", ha=ALL_SOIL.site_ha_treated), ha="left", va="bottom", fontsize=5.6, color=INK)
    for m in METHODS:
        r = Z[(Z.definition == d) & (Z.method == m)].sort_values("catch_at_least")
        ax.plot(r.share_caught, r.site_ha_treated, "-", color=COL[m], lw=1.0, zorder=3)
        ax.plot(r.share_caught, r.site_ha_treated, MARK[m], color=COL[m], ms=3.8, mec="white", mew=0.35, ls="none", zorder=4, label=t("m." + m))
        r90 = DECI.loc[(d, m, 0.9)]
        xj = float(r90.share_caught) + JITTER[m]
        ax.plot([xj, xj], [float(r90.site_ha_min), float(r90.site_ha_max)], color=COL[m], lw=0.75, alpha=0.55, zorder=2)
        ax.plot([xj - 0.004, xj + 0.004], [float(r90.site_ha_min), float(r90.site_ha_min)], color=COL[m], lw=0.65, alpha=0.55, zorder=2)
        ax.plot([xj - 0.004, xj + 0.004], [float(r90.site_ha_max), float(r90.site_ha_max)], color=COL[m], lw=0.65, alpha=0.55, zorder=2)
    ax.set_xlim(0.5, 1.03)
    ax.set_ylim(0, 19.5)
    ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax.set_xticklabels(["50%", "60%", "70%", "80%", "90%", "100%"])
    ax.grid(color=GRID, lw=0.4)
    ax.set_axisbelow(True)
    ax.set_xlabel(tt("fig17.x"))
    ax.set_ylabel(tt("fig17.y"))
    if d == "park":
        ax.legend(loc="upper left", bbox_to_anchor=(0.0, -0.21), ncol=4, fontsize=5.8, handletextpad=0.1, columnspacing=1.1, borderpad=0)
y = para(fig, 1, y0 + AH + 19.5, tt("fig17.ab.note", r=N_REPEATS, tp=int(DECI.loc[("park", "zone", 1.0)].test_predictions), n=len(T)), W - 2) + 3


# ---------------------------------------------------------------- (c) 15-split cover frequency maps, definition 1, 90 % target recall
def fold_cover_frequency(m, catch):
    """Share of the 15 fold-paired models covering each cell at target recall `catch`."""
    d = CVP[CVP.method == m]
    recs = [(int(rep), int(fold), need_park.reindex(g.cell_id).to_numpy(float), g.pred_lev_ge_medium.to_numpy(float))
            for (rep, fold), g in d.groupby(["repeat", "fold"], sort=True)]
    fmap = FOLD_MAPS[m]
    assert len(fmap) == len(recs) == 15
    soil_m = SOIL
    obs_need = need_park.reindex(G.df.cell_id)
    has_obs = obs_need.notna().to_numpy()
    obs_pos = (obs_need.fillna(0.0).to_numpy() == 1.0)
    acc = np.zeros(len(G.df), dtype=np.float64)
    for idx_f, (rep_i, fold_k, _, _) in enumerate(recs):
        yc = np.concatenate([x[2] for x in recs if x[0] == rep_i and x[1] != fold_k])
        pc = np.concatenate([x[3] for x in recs if x[0] == rep_i and x[1] != fold_k])
        cuts = np.unique(np.concatenate([pc, [0.0]]))[::-1]
        ok = [c for c in cuts if (pc[yc == 1] >= c).mean() >= catch - 1e-12]
        tau = float(ok[0]) if ok else 0.0
        pm_f = fmap[idx_f, :, 0].astype(np.float64)
        cov_f = soil_m & np.where(has_obs, obs_pos, pm_f >= tau)
        acc += cov_f.astype(np.float64)
    return acc / len(recs)


y = heading(fig, 1, y, "c", tt("fig17.c", a=min(ALL_M4_PARK90_HA), b=max(ALL_M4_PARK90_HA)), W - 2, tt("fig17.c.sub"))
PURP_CMAP = LinearSegmentedColormap.from_list("cover_freq", ["#ece9f2", "#b3a2cf", "#5b3f8c"])
mw = 35.5
mh = mw * MAP_RATIO
gap_m = (W - 6 - 4 * mw) / 3.0
im_c = None
for j, m in enumerate(METHODS):
    r = DECI.loc[("park", m, 0.9)]
    freq = fold_cover_frequency(m, 0.9)
    mean_ha_from_map = float(freq[SOIL].sum() * 25.0 / 10000.0)
    assert abs(round(mean_ha_from_map, 2) - float(r.site_ha_treated)) <= 0.01, (m, mean_ha_from_map, r.site_ha_treated)
    ax = axmm(fig, 3 + j * (mw + gap_m), y + 5.5, mw, mh)
    im_c = site_map(ax, freq, PURP_CMAP, 0.0, 1.0)
    method_head(ax, m, size=6.0)
    if j == 0:
        G.scalebar(ax, x=G.extent[0] + 5, y=G.extent[2] - 14)
    if j == len(METHODS) - 1:
        G.north(ax, y=G.extent[3] - 75)
    ax.text(0.5, -0.04, tt("fig17.c.map", ha=r.site_ha_treated, lo=r.site_ha_min, hi=r.site_ha_max, c=100 * r.share_caught),
            transform=ax.transAxes, ha="center", va="top", fontsize=5.5, color=INK, linespacing=1.22)
y = y + 5.5 + mh + 11.0
cbar(fig, im_c, 3, y, 62, tt("fig17.c.bar"), [0, 0.25, 0.5, 0.75, 1.0], ["0%", "25%", "50%", "75%", "100%"])
box(fig, 78, y - 0.3, 3.0, 2.4, fc=STRUCT)
textmm(fig, 82.2, y - 0.4, t("k.struct"), size=5.8, color=INK2)
y += 8.0

# ---------------------------------------------------------------- decision definitions and stratigraphic limits
DECH = pd.read_csv(os.path.join(CHECKS, "09_decision_by_horizon.csv"))
deep90 = DECH[(DECH.horizon == "deep_gt_1m") & (DECH.definition == "park") & (DECH.catch_at_least == 0.9) & (DECH.method.isin(METHODS))].site_ha_treated
r_nca = DECI.loc[("park", "nca", 0.9)]
r_zone = DECI.loc[("park", "zone", 0.9)]
r_rule = DECI.loc[("park", "rule_ca", 0.9)]
r_rf = DECI.loc[("park", "rf", 0.9)]
y_box = y
y += 2.5
textmm(fig, 3.5, y, tt("fig17.prov.head"), size=6.4, fontweight="bold")
y += 4.2
items = [
    tt("fig17.prov1"),
    tt("fig17.prov2"),
    tt("fig17.prov3", mm=int(round(m3 / cell_m2 * 1000)), m3=int(m3), all="{:,}".format(int(ALL_SOIL.cover_soil_m3))),
    tt("fig17.vol90",
       nca="{:,}".format(int(r_nca.cover_soil_m3)),
       nlo="{:,}".format(int(round(r_nca.site_ha_min * 400 * 15))),
       nhi="{:,}".format(int(round(r_nca.site_ha_max * 400 * 15))),
       rule="{:,}".format(int(r_rule.cover_soil_m3)),
       zone="{:,}".format(int(r_zone.cover_soil_m3)),
       zmed="{:,}".format(int(round(r_zone.site_ha_median * 400 * 15))),
       rf="{:,}".format(int(r_rf.cover_soil_m3)),
       dlo=float(deep90.min()),
       dhi=float(deep90.max())),
]
for i, s_item in enumerate(items):
    textmm(fig, 3.5, y, "%d" % (i + 1), size=5.8, color=INK2, fontweight="bold")
    y += block(fig, 7.5, y, s_item, W - 11, 5.7, color=INK) + 1.1
y += 1.3
box(fig, 1.3, y_box, W - 2.6, y - y_box, ec=INK2, ls=(0, (3, 2)), lw=0.7)

fill("fig17.finding", lo=pct(min(ALL_M4_NOMISS)), hi=pct(max(ALL_M4_NOMISS)),
     a=min(ALL_M4_PARK90_HA), b=max(ALL_M4_PARK90_HA), tot=ALL_SOIL.site_ha_treated,
     nca_m=r_nca.site_ha_treated, nca_lo=r_nca.site_ha_min, nca_hi=r_nca.site_ha_max,
     z_m=r_zone.site_ha_treated, z_med=r_zone.site_ha_median)
finish(fig, FIGS, "fig17_remediation_decision")
print("fig17 written; height used %.0f of %d mm; 15-split mean ha at 90%% target recall: %s" % (y, H, ALL_M4_PARK90_HA))
