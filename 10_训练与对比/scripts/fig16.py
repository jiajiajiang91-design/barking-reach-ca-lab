"""Figure 16 (steps 5-6): limits set by the model and by the fill material.

(a) information used for one cell by the rule-based CA, the neural CA and the random forest (settings in mlcommon.CFG, data/splits.csv,
    data/input_channels.csv, data/ca_steps.npz, defaults of the installed scikit-learn)
(b) error reduction for the contamination level by method and setting (04_scores_by_split.csv, 07_sensitivity.csv)
(c) share of the variance between holes (09_数据清洗与图层/checks/05_within_hole_variance.csv, 09_数据清洗与图层/data/samples_clean.csv)
(d) black ash fill at the 2020 locations by measured level (09_数据清洗与图层/data/cells_clean.csv, 09_数据清洗与图层/checks/08_associations.csv)
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig16.py [zh] [bare]
"""
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chainbase import *
import sklearn
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier

# ---------------------------------------------------------------- numbers
n_ch = int(CH.included.sum())
n_weights = nca_weight_count(n_ch, CFG)
rule_steps = int(np.load(os.path.join(DATA, "ca_steps.npz"))["rule_steps"])
roles = SP[SP.scheme == "random"].groupby(["repeat", "fold"]).role.value_counts().unstack()
fitval = roles["fit"] + roles["validation"]
vtxt = "%d" % roles["validation"].min() if roles["validation"].nunique() == 1 else "%d–%d" % (roles["validation"].min(), roles["validation"].max())
assert len(roles) == N_SPLITS and RandomForestRegressor().max_features == 1.0 and RandomForestClassifier().max_features == "sqrt"
sq = max(1, int(np.sqrt(n_ch)))
RF_SENS = SENS[SENS.model == "random forest"].copy()
RF_SENS["leaf"] = RF_SENS.setting.str.extract(r"leaf (\d+)").astype(int)
assert (RF_SENS.setting.str.contains("main run") == (RF_SENS.leaf == CFG["rf_min_leaf"])).all()
leaves = sorted(RF_SENS.leaf)
leaves_txt = ("、".join(map(str, leaves[:-1])) + " 和 %d" if ZH else ", ".join(map(str, leaves[:-1])) + " and %d") % leaves[-1]
LEVEL_NAME = {0: tt("ch.low"), 1: tt("ch.medium"), 2: tt("ch.high")}

H = 300
fig = new300(H)

# ---------------------------------------------------------------- (a) what each method uses for one cell
y = heading(fig, 1, 2, "a", tt("fig16.a"), W - 2)
MS = ["rule_ca", "nca", "rf"]
CX, CW = [36, 82.5, 129], 43.5
LW = 33
TINT = {m: tuple(np.array(plt.matplotlib.colors.to_rgb(COL[m])) * 0.35 + 0.65) for m in MS}
reads = {"rule_ca": True, "nca": True, "rf": False}
for m, x in zip(MS, CX):                                             # name, colour bar, 3 x 3 icon
    textmm(fig, x + CW / 2, y + 0.5, t("m." + m), size=6.4, fontweight="bold", ha="center")
    hline(fig, x + 2, x + CW - 2, y + 4.0, color=COL[m], lw=1.8, solid_capstyle="butt")
    s, x0, y0 = 2.6, x + CW / 2 - 3.9, y + 5.4
    for r in range(3):
        for c in range(3):
            centre = r == 1 and c == 1
            fc = COL[m] if centre else (TINT[m] if reads[m] else "white")
            box(fig, x0 + c * s, y0 + r * s, s, s, fc=fc, ec="white" if (centre or reads[m]) else AXIS, lw=0.5)
y = y + 5.4 + 3 * 2.6 + 2.5
ROWS = [("fig16.row.layers", [tt("fig16.zone_only"), tt("fig16.all_layers", l=len(LAYERS), c=n_ch), tt("fig16.all_layers", l=len(LAYERS), c=n_ch)]),
        ("fig16.row.meas", [tt("fig16.meas.ca"), tt("fig16.meas.ca"), tt("fig16.meas.rf")]),
        ("fig16.row.neigh", [tt("fig16.neigh.rule_ca"), tt("fig16.neigh.nca"), tt("fig16.neigh.rf")]),
        ("fig16.row.rule", [tt("fig16.rule.rule_ca"), tt("fig16.rule.nca", w="{:,}".format(n_weights)), tt("fig16.rule.rf", t=CFG["rf_trees"])]),
        ("fig16.row.repeat", [tt("fig16.rep.rule_ca", s=rule_steps), tt("fig16.rep.nca", s=CFG["steps"]), tt("fig16.rep.rf")]),
        ("fig16.row.fit", [tt("fig16.fit.rule_ca", lo=fitval.min(), hi=fitval.max()),
                           tt("fig16.fit.nca", f1=roles["fit"].min(), f2=roles["fit"].max(), v=vtxt), tt("fig16.fit.rf", lo=fitval.min(), hi=fitval.max())])]
hline(fig, 1, W - 1, y, color=INK, lw=0.6)
for j, (key, cells) in enumerate(ROWS):
    yy = y + 1.3
    hs = [block(fig, 2, yy, tt(key), LW - 3, 5.8, color=INK2, weight="bold")]
    hs += [block(fig, x + 1.5, yy, s, CW - 3, 5.8) for x, s in zip(CX, cells)]
    rh = max(hs) + 2.6
    if j % 2 == 0:
        box(fig, 1, y, W - 2, rh, fc="#f7f7f7")
    y += rh
hline(fig, 1, W - 1, y, color=INK, lw=0.6)
y += 2.4
kx = 1                                                               # key of the 3 x 3 icons (drawn in the colour of each method)
for kind, key in [("cell", "fig16.icon.cell"), ("used", "fig16.icon.used"), ("unused", "fig16.icon.unused")]:
    fc = {"cell": INK2, "used": "#cfcfcf", "unused": "white"}[kind]
    box(fig, kx, y, 2.4, 2.4, fc=fc, ec=AXIS if kind == "unused" else "none", lw=0.5)
    kx += 3.4 + width_mm(fig, textmm(fig, kx + 3.4, y - 0.1, tt(key), size=5.6, color=INK2)) + 5
y += 5.2
y = para(fig, 1, y, tt("fig16.rf", t=CFG["rf_trees"], lo=fitval.min(), hi=fitval.max(), leaves=leaves_txt) + ("" if ZH else " ")
         + tt("fig16.rf.feat", nc=NC, ch=n_ch, nb=len(BIN), sq=sq, ver=sklearn.__version__), W - 2, size=5.8, color=INK)
y = para(fig, 1, y, tt("fig16.logic"), W - 2, size=5.8, color=INK2) + 3

# ---------------------------------------------------------------- (b) error reduction for the level by method and setting
main = {m: R[(R.method == m) & (R.outcome == "level")].skill for m in ("zone", "rf", "nca")}
for m in main:
    assert abs(main[m].mean() - SKILL.loc[m, "level"]) < 1e-5
assert abs(RF_SENS[RF_SENS.leaf == CFG["rf_min_leaf"]].level.iloc[0] - SKILL.loc["rf", "level"]) < 1e-4
means3 = [SKILL.loc[m, "level"] for m in ("zone", "rf", "nca")]
ca_all = list(ALT.level) + [SKILL.loc["nca", "level"]]
y = heading(fig, 1, y, "b", tt("fig16.b", a=min(means3), b=max(means3), c=min(ca_all), d=max(ca_all)), W - 2,
            tt("fig16.b.sub", n=N_SPLITS, rule=signed(SKILL.loc["rule_ca", "level"])))
rows = [("zone", t("m.zone"), main["zone"], None)]
for leaf in [CFG["rf_min_leaf"]] + [l for l in leaves if l != CFG["rf_min_leaf"]]:
    lab = tt("fig16.set.leaf_used" if leaf == CFG["rf_min_leaf"] else "fig16.set.leaf", v=leaf)
    rows.append(("rf", lab, main["rf"] if leaf == CFG["rf_min_leaf"] else None, RF_SENS[RF_SENS.leaf == leaf].level.iloc[0]))
rows.append(("nca", tt("fig16.set.main"), main["nca"], None))
for _, r in ALT.iterrows():
    mt = re.match(r"^(learning rate|hidden units|steps|weight decay|hidden share) (\S+) \(main (\S+)\)$", r.setting)
    assert mt, r.setting
    rows.append(("nca", tt("fig16.set." + mt.group(1), v=mt.group(2), m=mt.group(3)), None, r.level))
nr = len(rows)
hb = 4.0 * nr
ax = axmm(fig, 74, y + 4, W - 90, hb)
stripes(ax, nr)
for i, (m, lab, d, val) in enumerate(rows):
    yy = nr - 1 - i
    if d is not None:
        range_dot(ax, d, yy, COL[m], MARK[m], ms=3.8)
    else:
        ax.plot(val, yy, MARK[m], mfc="white", mec=COL[m], mew=0.8, ms=3.4, ls="none", zorder=4)
    ax.text(1.04, yy, "%.2f" % (d.mean() if d is not None else val), transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=5.8, color=INK)
ax.text(1.04, nr - 0.45, tt("fig16.b.mean"), transform=ax.get_yaxis_transform(), ha="left", va="bottom", fontsize=5.4, color=INK2)
rows_axis(ax, ["" if r[0] == "zone" else r[1] for r in rows], size=5.8)
for m, first in (("zone", 0), ("rf", 1), ("nca", 1 + len(leaves))):
    count = sum(1 for r in rows if r[0] == m)
    textmm(fig, 2.5, y + 4 + (first + count / 2) * 4.0 - 1.3, t("m." + m), size=6.2, fontweight="bold")
    fig.add_artist(Line2D([1.2 / W, 1.2 / W], [1 - (y + 4 + first * 4.0 + 0.5) / H, 1 - (y + 4 + (first + count) * 4.0 - 0.5) / H],
                          transform=fig.transFigure, color=COL[m], lw=1.8, solid_capstyle="butt"))
ax.axvline(0, color=INK, lw=0.7)
ax.set_xlim(min(min(d.min() for d in main.values()), min(ca_all)) - 0.04, max(d.max() for d in main.values()) + 0.04)
ax.set_xlabel(tt("fig16.b.x"))
y = y + 4 + hb + 12

# ---------------------------------------------------------------- (c) variance between and within holes; (d) black ash fill by level
XC, WC = 1, 86
XD, WD = 91, W - 92
order = ["As", "BaP", "TPH", "Pb", "CN"]
others = [k for k in order if k != "As"]
yc = heading(fig, XC, y, "c", tt("fig16.c", a=pct(SHARE["As"]), mx=pct(max(SHARE[k] for k in others))), WC,
             tt("fig16.c.sub", slo=WH.samples.min(), shi=WH.samples.max(), h=int(WH.holes.iloc[0]), h2=H2, bdl=pct(CN_BDL_SAMPLES)))
yd = heading(fig, XD, y, "d", tt("fig16.d", a=ASH.loc[2, "sum"], b=ASH.loc[2, "count"]), WD,
             tt("fig16.d.sub", n=int(ASH["count"].sum()), r=ASH_LEVEL.effect, rw=ASH_LEVEL.effect_within_zone, pw=ASH_LEVEL.p_within_zone_adjusted))
y0 = max(yc, yd) + 3
BETWEEN, WITHIN = "#4d4d4d", "#d3d3d3"
cx = axmm(fig, 32, y0, WC - 46, 4.6 * len(order))
for i, k in enumerate(order):
    yy = len(order) - 1 - i
    b = SHARE[k]
    cx.barh(yy, b, height=0.62, color=BETWEEN, lw=0, label=tt("fig16.c.between") if i == 0 else None)
    cx.barh(yy, 1 - b, left=b, height=0.62, color=WITHIN, lw=0, label=tt("fig16.c.within") if i == 0 else None)
    if b >= 0.08:                                                    # a narrow segment gets a smaller label
        cx.text(b / 2, yy, "%d%%" % pct(b), ha="center", va="center", fontsize=5.8 if b >= 0.15 else 4.8, color="white",
                fontweight="bold" if b >= 0.15 else "normal")
    cx.text(b + (1 - b) / 2, yy, "%d%%" % pct(1 - b), ha="center", va="center", fontsize=5.8, color=INK)
    if k == "CN":
        cx.text(1.02, yy, tt("fig16.c.cn"), ha="left", va="center", fontsize=5.2, color=INK2, transform=cx.get_yaxis_transform())
rows_axis(cx, [ind(k) for k in order], size=5.8)
cx.set_xlim(0, 1)
cx.set_xticks([0, 0.25, 0.5, 0.75, 1])
cx.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
cx.set_xlabel(tt("fig16.c.x"))
cx.legend(loc="upper left", bbox_to_anchor=(0, -0.42), ncol=1, fontsize=5.6, handlelength=1.2, handletextpad=0.4, borderpad=0, labelspacing=0.3)

ASHC, NOASH = "#7a5c3e", "#e9e2da"
dx = axmm(fig, XD + 25, y0, WD - 30, 4.6 * 3)
for i, lev in enumerate([2, 1, 0]):
    yy = 2 - i
    a, n = ASH.loc[lev, "sum"], ASH.loc[lev, "count"]
    dx.barh(yy, a / n, height=0.62, color=ASHC, lw=0, label=tt("fig16.d.yes") if i == 0 else None)
    dx.barh(yy, 1 - a / n, left=a / n, height=0.62, color=NOASH, lw=0, label=tt("fig16.d.no") if i == 0 else None)
    dx.text(a / n / 2, yy, "%d" % a, ha="center", va="center", fontsize=5.8, color="white", fontweight="bold")
    dx.text(a / n + (1 - a / n) / 2, yy, "%d" % (n - a), ha="center", va="center", fontsize=5.8, color=INK)
rows_axis(dx, [tt("fig16.d.row", name=LEVEL_NAME[l], n=ASH.loc[l, "count"]) for l in [2, 1, 0]], size=5.8)
dx.set_xlim(0, 1)
dx.set_xticks([0, 0.25, 0.5, 0.75, 1])
dx.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
dx.set_xlabel(tt("fig16.d.x"))
dx.legend(loc="upper left", bbox_to_anchor=(0, -0.75), ncol=1, fontsize=5.6, handlelength=1.2, handletextpad=0.4, borderpad=0, labelspacing=0.3)
y = y0 + 4.6 * len(order) + 22

fill("fig16.finding", z=SKILL.loc["zone", "level"], rf=SKILL.loc["rf", "level"], n=SKILL.loc["nca", "level"], k=len(ALT), lo=ALT.level.min(), hi=ALT.level.max(),
     a=pct(SHARE["As"]), olo=pct(min(SHARE[k] for k in ("Pb", "BaP", "TPH"))), ohi=pct(max(SHARE[k] for k in ("Pb", "BaP", "TPH"))), h=H2)
finish(fig, FIGS, "fig16_model_and_material")
print("fig16 written; height used %.0f of %d mm; weights %d, channels %d, rule steps %d, fit+val %d-%d, sklearn %s"
      % (y, H, n_weights, n_ch, rule_steps, fitval.min(), fitval.max(), sklearn.__version__))
