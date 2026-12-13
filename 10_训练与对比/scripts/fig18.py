"""Figure 18 (Submission Figure 1): depth-stratified exceedances relative to mapped infill, priority verification margin,
and 4-method random vs 100 m spatial-block ROC-AUC across depth horizons.

Reads data/model_inputs.csv, data/targets.csv, data/targets_by_horizon.csv, checks/04_horizon_scores_summary.csv, checks/06_map_groups.csv.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig18.py [zh] [bare]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figbase import *

TH = pd.read_csv(os.path.join(DATA, "targets_by_horizon.csv"))
HZ = pd.read_csv(os.path.join(CHECKS, "04_horizon_scores_summary.csv"))
GROUPS = pd.read_csv(os.path.join(CHECKS, "06_map_groups.csv")).set_index(["zone", "infilled_land"])

# Merge coordinates and infill flag for each horizon
thm = TH.merge(M[["cell_id", "d6_infilled_n"]], on="cell_id", how="left")


def hdata(hkey):
    d = thm[(thm.horizon == hkey) & (thm.lev_ge_medium.notna())].copy()
    d["exc"] = d.lev_ge_medium.astype(int)
    ins = d[d.d6_infilled_n == 1]
    out = d[d.d6_infilled_n == 0]
    return d, int(ins.exc.sum()), len(ins), int(out.exc.sum()), len(out)


d_sh, sh_in_k, sh_in_n, sh_out_k, sh_out_n = hdata("shallow_0_1m")
d_dp, dp_in_k, dp_in_n, dp_out_k, dp_out_n = hdata("deep_gt_1m")
d_al, al_in_k, al_in_n, al_out_k, al_out_n = hdata("all_depths")
n_overlap = len(set(d_sh.cell_id) & set(d_dp.cell_id))
outside_br = GROUPS.loc[("Breach", "not infilled")]

# Verify exact numbers
assert (sh_in_k, sh_in_n, sh_out_k, sh_out_n) == (1, 10, 9, 81)
assert (dp_in_k, dp_in_n, dp_out_k, dp_out_n) == (18, 26, 6, 43)
assert (al_in_k, al_in_n, al_out_k, al_out_n) == (19, 27, 11, 106)
assert n_overlap == 27 and int(outside_br.cells_without_sample) == 213

H = 165
fig = new(H)

# ---------------------------------------------------------------- (a) Three depth & margin maps
xa_end = 99.0
xb = 104.0
ya = heading(fig, 1, 2, "a", t("fig18.a"), xa_end - 1, t("fig18.a.sub", n_overlap, len(T)))
yb = heading(fig, xb, 2, "b", t("fig18.b"), W - xb - 1)
ym = max(ya, yb) + 6.5

mw = 29.0
mh = mw * MAP_RATIO
EXC_COL = "#a61c3c"
CHK_COL = "#f0a500"

infill_arr = M.d6_infilled_n.to_numpy(float)
breach_margin_unsampled = (M.zone.to_numpy() == "Breach") & (M.d6_infilled_n.to_numpy() == 0) & (M.sampled.to_numpy() == 0) & SOIL


def base_infill_map(ax, show_margin=False):
    G.base(ax, zones=True)
    # Draw soil background and mapped infill
    G.show(ax, np.where(SOIL & (infill_arr == 0), 1.0, np.nan), ListedColormap([SITE_FILL]))
    G.show(ax, np.where(SOIL & (infill_arr == 1), 1.0, np.nan), ListedColormap([INFILL]))
    if show_margin:
        G.show(ax, np.where(breach_margin_unsampled, 1.0, np.nan), ListedColormap([CHK_COL]))
    G.show(ax, np.where(SOIL, np.nan, 1.0), ListedColormap([STRUCT]))
    ax.set_ylim(G.extent[2] - 12, G.extent[3] + 12)
    ax.set_xlim(G.extent[0] - 12, G.extent[1] + 12)


maps_spec = [
    (d_sh, t("fig18.m1"), t("fig18.m1.s", int(d_sh.exc.sum()), len(d_sh), 100 * d_sh.exc.mean()), False),
    (d_dp, t("fig18.m2"), t("fig18.m1.s", int(d_dp.exc.sum()), len(d_dp), 100 * d_dp.exc.mean()), False),
    (d_al[(d_al.zone == "Breach") & (d_al.d6_infilled_n == 0)], t("fig18.m3"),
     t("fig18.m3.s", int(outside_br.cells_without_sample), int(outside_br.sampled_locations)), True),
]

for i, (df_pts, ttl, sub_ttl, is_m) in enumerate(maps_spec):
    ax = axmm(fig, 1.5 + i * (mw + 4.2), ym, mw, mh)
    base_infill_map(ax, show_margin=is_m)
    ok = df_pts[df_pts.exc == 0]
    ex = df_pts[df_pts.exc == 1]
    ax.scatter(ok.easting, ok.northing, s=7.5, facecolor="white", edgecolor=INK, linewidth=0.55, zorder=6)
    if len(ex):
        ax.scatter(ex.easting, ex.northing, s=10.5, facecolor=EXC_COL, edgecolor="white", linewidth=0.45, zorder=7)
    ax.text(0.5, 1.055, ttl, transform=ax.transAxes, ha="center", va="bottom", fontsize=6.2, color=INK, fontweight="bold")
    ax.text(0.5, 1.008, sub_ttl, transform=ax.transAxes, ha="center", va="bottom", fontsize=5.3, color=INK2)
    if i == 0:
        G.scalebar(ax, x=G.extent[0] + 5, y=G.extent[2] - 14)
    if i == 2:
        G.north(ax, y=G.extent[3] - 75)

fig.legend(
    [
        plt.Line2D([0], [0], marker="o", ls="", mfc=EXC_COL, mec="white", ms=4.2),
        plt.Line2D([0], [0], marker="o", ls="", mfc="white", mec=INK, mew=0.55, ms=3.8),
        Rectangle((0, 0), 1, 1, fc=INFILL),
        Rectangle((0, 0), 1, 1, fc=CHK_COL),
        Rectangle((0, 0), 1, 1, fc=STRUCT),
        zone_key(),
    ],
    [t("fig18.k.exc"), t("fig18.k.ok"), t("fig18.k.inf"), t("fig18.k.chk"), t("k.struct"), t("map.zone_line")],
    loc="upper left",
    bbox_to_anchor=(1.5 / W, 1 - (ym + mh + 3.0) / H),
    ncol=3,
    fontsize=5.3,
    handletextpad=0.3,
    columnspacing=0.9,
    handlelength=1.2,
    borderpad=0,
    borderaxespad=0,
)

# ---------------------------------------------------------------- (b) Paired horizontal bar chart (Infill vs Outside by depth)
axb = axmm(fig, xb + 17, ym + 2, W - (xb + 17) - 2, 37)
bars_data = [
    (t("fig18.b.h1"), sh_in_k, sh_in_n, sh_out_k, sh_out_n),
    (t("fig18.b.h2"), dp_in_k, dp_in_n, dp_out_k, dp_out_n),
    (t("fig18.b.h3"), al_in_k, al_in_n, al_out_k, al_out_n),
]
stripes(axb, len(bars_data))
bh = 0.28
for idx_r, (lbl, ik, in_, ok_, on_) in enumerate(bars_data):
    yy = len(bars_data) - 1 - idx_r
    p_in = 100.0 * ik / in_
    p_out = 100.0 * ok_ / on_
    axb.barh(yy + bh / 2 + 0.03, p_in, height=bh, color="#2b8cbe", edgecolor="none", label=t("fig18.b.in") if idx_r == 0 else None)
    axb.barh(yy - bh / 2 - 0.03, p_out, height=bh, color="#bdc9e1", edgecolor=INK2, linewidth=0.35, label=t("fig18.b.out") if idx_r == 0 else None)
    axb.text(p_in + 1.5, yy + bh / 2 + 0.03, "%.1f%% (%d/%d)" % (p_in, ik, in_), va="center", ha="left", fontsize=5.3, color=INK, fontweight="bold" if idx_r == 1 else "normal")
    axb.text(p_out + 1.5, yy - bh / 2 - 0.03, "%.1f%% (%d/%d)" % (p_out, ok_, on_), va="center", ha="left", fontsize=5.3, color=INK2)

rows_axis(axb, [x[0] for x in bars_data], size=5.6)
axb.set_xlim(0, 102)
axb.set_xticks([0, 25, 50, 75])
axb.tick_params(axis="x", labelsize=5.5)
axb.set_xlabel(t("fig18.b.x"), fontsize=5.8)
axb.legend(loc="upper left", bbox_to_anchor=(0.0, 1.18), ncol=2, fontsize=5.4, handletextpad=0.3, columnspacing=1.0, borderpad=0)

para(fig, xb, ym + 48.5, t("fig18.b.note", n_overlap, int(outside_br.cells_without_sample), outside_br.p_zone, outside_br.p_nca), W - xb - 1, size=5.4)

# ---------------------------------------------------------------- (c) Three-panel Pooled ROC-AUC: Random vs 100 m Spatial Blocks
yc_top = ym + mh + 13.5
yc = heading(fig, 1, yc_top, "c", t("fig18.c"), W - 2)
y_auc = yc + 6.5

horizons_spec = [
    ("shallow_0_1m", t("fig18.b.h1").replace("\n", " ")),
    ("deep_gt_1m", t("fig18.b.h2").replace("\n", " ")),
    ("all_depths", t("fig18.b.h3").replace("\n", " ")),
]
pw = 41.0
gap_x = 6.5
x0_auc = 31.5
ph = 24.0

for hi, (hkey, htitle) in enumerate(horizons_spec):
    axc = axmm(fig, x0_auc + hi * (pw + gap_x), y_auc, pw, ph)
    stripes(axc, len(METHODS))
    axc.axvline(0.5, color=INK2, lw=0.7, ls="--", zorder=2)
    sub_r = HZ[(HZ.horizon == hkey) & (HZ.scheme == "random")].set_index("method")
    sub_b = HZ[(HZ.horizon == hkey) & (HZ.scheme == "block")].set_index("method")
    for mi, m in enumerate(METHODS):
        yy = len(METHODS) - 1 - mi
        vr = float(sub_r.loc[m, "need_auc_pooled"])
        vb = float(sub_b.loc[m, "need_auc_pooled"])
        axc.plot([vb, vr], [yy, yy], color=COL[m], lw=1.2, alpha=0.85, zorder=3)
        axc.plot(vb, yy, marker="s", mfc=COL[m], mec="white", mew=0.4, ms=4.5, zorder=4,
                 label=t("fig18.c.blk") if (hi == 0 and mi == 0) else None)
        axc.plot(vr, yy, marker="o", mfc="white", mec=COL[m], mew=1.25, ms=4.6, zorder=5,
                 label=t("fig18.c.rand") if (hi == 0 and mi == 0) else None)
    axc.set_xlim(0.32, 0.92)
    axc.set_xticks([0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
    axc.tick_params(axis="x", labelsize=5.4)
    axc.set_title(htitle, fontsize=6.0, fontweight="bold", color=INK, pad=4)
    if hi == 0:
        rows_axis(axc, [t("m." + m) for m in METHODS], size=5.8)
    else:
        axc.set_yticks(range(len(METHODS)))
        axc.set_yticklabels([])
        axc.set_ylim(-0.6, len(METHODS) - 0.4)
        axc.tick_params(axis="y", length=0)
        axc.spines["left"].set_visible(False)
    if hi == 1:
        axc.set_xlabel(t("fig18.c.x"), fontsize=6.0)

# Legend for Random vs Spatial-block markers + 0.50 chance line
fig.legend(
    [
        plt.Line2D([0], [0], marker="o", ls="", mfc="white", mec=INK, mew=1.2, ms=4.5),
        plt.Line2D([0], [0], marker="s", ls="", mfc=INK, mec="white", mew=0.4, ms=4.5),
        plt.Line2D([0], [0], color=INK2, lw=0.8, ls="--"),
    ],
    [t("fig18.c.rand"), t("fig18.c.blk"), t("fig18.c.ch")],
    loc="upper left",
    bbox_to_anchor=(x0_auc / W, 1 - (y_auc + ph + 8.5) / H),
    ncol=3,
    fontsize=5.5,
    handletextpad=0.4,
    columnspacing=1.4,
    borderpad=0,
    borderaxespad=0,
)

sh_aucs = [float(HZ[(HZ.horizon == "shallow_0_1m") & (HZ.scheme == "random") & (HZ.method == m)].need_auc_pooled.iloc[0]) for m in METHODS]
dp_aucs = [float(HZ[(HZ.horizon == "deep_gt_1m") & (HZ.scheme == "random") & (HZ.method == m)].need_auc_pooled.iloc[0]) for m in METHODS]
dp_blk = HZ[(HZ.horizon == "deep_gt_1m") & (HZ.scheme == "block")].set_index("method").need_auc_pooled

finish(
    fig,
    FIGS,
    "fig18_depth_stratification",
    (),
    (
        dp_in_k, dp_in_n, 100 * dp_in_k / dp_in_n,
        dp_out_k, dp_out_n, 100 * dp_out_k / dp_out_n,
        100 * sh_in_k / sh_in_n, sh_in_k, sh_in_n,
        100 * sh_out_k / sh_out_n, sh_out_k, sh_out_n,
        min(sh_aucs), max(sh_aucs),
        min(dp_aucs), max(dp_aucs),
        float(dp_blk.loc["rule_ca"]), float(dp_blk.loc["rf"]), float(dp_blk.loc["nca"]),
    ),
)
print("fig18 written OK")
