"""Figure 13: the verification chain from the hypotheses to the results, one row per step (question, data and method, result, verdict).

Every number is read from the check files (loaded and checked in chainbase.py):
  09_数据清洗与图层/checks/03_noise_by_scale.csv, 05_within_hole_variance.csv, 09_数据清洗与图层/data/cells_clean.csv, samples_clean.csv
  10_训练与对比/checks/04_scores_summary.csv, 04_scores_by_split.csv, 04_pairs.csv, 05_samples_removed.csv, 05_importance.csv,
  07_sensitivity.csv, 08_no_neighbour.csv, 09_decision.csv
Text: scripts/figtext_chain.py.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig13.py [zh] [bare]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chainbase import *

ratio = lambda v: 10 ** v
near, anyt = NS.nearest_location_same_zone, NS.any_two_locations_same_zone
fill("fig13.finding", nca=signed(SKILL.loc["nca", "level"]),
     lo=pct(min(NO_MISS)), hi=pct(max(NO_MISS)), p90_lo=min(PARK90_HA), p90_hi=max(PARK90_HA))
fill("fig13.k1", nn=int(NS.n_nearest.iloc[0]), sp=SPACING, na="{:,}".format(int(NS.n_same_zone.iloc[0])), nv=len(NS))
fill("fig13.k2", r=N_REPEATS, n=N_SPLITS)
fill("fig13.k3", n=N_SPLITS)
fill("fig13.k4", l=len(IMP_NCA))
fill("fig13.k5", k=len(ALT))
fill("fig13.k6", h=H2)
fill("fig13.r1", a1=ratio(near["As"]), a2=ratio(anyt["As"]), b1=ratio(near["Pb"]), b2=ratio(anyt["Pb"]), c1=ratio(near["BaP"]), c2=ratio(anyt["BaP"]),
     d1=ratio(near["TPH"]), d2=ratio(anyt["TPH"]), plo=PADJ[DRAWN].min(), phi=PADJ[DRAWN].max())
LEAD_WINS = PR.splits_where_method_is_better[PR.splits_where_method_is_better > N_SPLITS // 2]
OTHER_WINS = PR.splits_where_method_is_better[PR.splits_where_method_is_better <= N_SPLITS // 2]
RF_LEV_WINS = int(PAIRS[(PAIRS.scheme == "random") & (PAIRS.method == "nca") & (PAIRS.against == "rf")].set_index("outcome").loc["level", "splits_where_method_is_better"])
fill("fig13.r2", k=len(SCORE_ROWS) - len(BELOW), lev=signed(SKILL.loc["rule_ca", "level"]), v1=signed(SKILL.loc["voronoi_1nn", "level"]))
fill("fig13.r3", lo=int(LEAD_WINS.min()), hi=int(LEAD_WINS.max()), n=N_SPLITS, k=len(LEAD_WINS),
     olo=int(OTHER_WINS.min()), ohi=int(OTHER_WINS.max()), ok=len(OTHER_WINS),
     a=signed(SKILL.loc["nca", "level"]), b=signed(SKILL.loc["rule_ca", "level"]),
     pb=int(PR.splits_where_method_is_better["Pb"]))
fill("fig13.r4", both=SKILL.loc["nca", "level"], lay=SKILL.loc["nca_layers", "level"], seed=signed(SKILL.loc["nca_seeds", "level"]), rm=RM_MAX, nb=NB_MAX,
     a=IMP_NCA["d6_infilled"], b=IMP_NCA["zone"], k=len(IMP_NCA) - 2, c=IMP_NCA.iloc[2])
fill("fig13.r5", z=SKILL.loc["zone", "level"], rf=SKILL.loc["rf", "level"], n=SKILL.loc["nca", "level"], k=len(ALT), lo=ALT.level.min(), hi=ALT.level.max())
fill("fig13.r6", a=pct(SHARE["As"]), b=pct(SHARE["Pb"]), c=pct(SHARE["BaP"]), d=pct(SHARE["TPH"]), e=pct(SHARE["CN"]), bdl=pct(CN_BDL_SAMPLES))
fill("fig13.r7", lo=pct(min(NO_MISS)), hi=pct(max(NO_MISS)), a=min(PARK90_HA), b=max(PARK90_HA), tot=ALL_SOIL.site_ha_treated,
     c=pct(min(ASB90_SHARE)), d=pct(max(ASB90_SHARE)))
fill("fig13.v3", a=signed(SKILL.loc["nca", "level"]), b=signed(SKILL.loc["rule_ca", "level"]))
fill("fig13.v7", a=min(PARK90_HA), b=max(PARK90_HA))
fill("fig13.c", p90_lo=min(PARK90_HA), p90_hi=max(PARK90_HA))
fill("fig13.a1", sp=SPACING, k=len(SCORE_ROWS) - len(BELOW), v1=signed(SKILL.loc["voronoi_1nn", "level"]))
fill("fig13.a2", rf_lev=RF_LEV_WINS, pb=int(PR.splits_where_method_is_better["Pb"]), n=N_SPLITS, lev=signed(SKILL.loc["nca", "level"]))
fill("fig13.a3", lo=pct(min(NO_MISS)), hi=pct(max(NO_MISS)), a=pct(min(PARK90_SHARE)), b=pct(max(PARK90_SHARE)), c=pct(min(ASB90_SHARE)), d=pct(max(ASB90_SHARE)))
fill("fig13.o1", sp=SPACING)
fill("fig13.o2", h1=ASH.loc[2, "sum"], h2=ASH.loc[2, "count"], m1=ASH.loc[1, "sum"], m2=ASH.loc[1, "count"], l1=ASH.loc[0, "sum"], l2=ASH.loc[0, "count"],
     pw=ASH_LEVEL.p_within_zone_adjusted)

H = 290
fig = new300(H)
VERDICT = {"no": dict(marker="o", mfc="white", mec=INK, fillstyle="full"), "yes": dict(marker="o", mfc=INK, mec=INK, fillstyle="full"),
           "part": dict(marker="o", mfc=INK, mec=INK, fillstyle="left", markerfacecoloralt="white"), "why": dict(marker="D", mfc=INK2, mec=INK2, fillstyle="full")}


def marker(x, y, kind, ms=4.2):
    fig.add_artist(Line2D([x / W], [1 - y / H], transform=fig.transFigure, ls="none", ms=ms if kind != "why" else ms * 0.8, mew=0.7, **VERDICT[kind]))


# ---------------------------------------------------------------- (a) hypotheses
y = heading(fig, 1, 2, "a", tt("fig13.a"), W - 2)
HX, HW = [1, 59, 117], 56.0
heights = []
for i in range(3):
    h1 = block(fig, HX[i] + 2, y + 3, tt("fig13.h%d.name" % (i + 1)), HW - 4, 6.2, weight="bold")
    heights.append(h1 + 1.2 + block(fig, HX[i] + 2, y + 3 + h1 + 1.2, tt("fig13.h%d" % (i + 1)), HW - 4, 5.8, color=INK2))
hb = max(heights) + 4.0
for i in range(3):
    box(fig, HX[i], y + 1, HW, hb, fc="#f3f3f3", rounded=True)
y = y + 1 + hb + 5

# ---------------------------------------------------------------- (b) seven steps
y = heading(fig, 1, y, "b", tt("fig13.b"), W - 2)
COLS = [(1, 37), (40, 41), (83, 55)]                                 # step and question; data and method; result
VX, VW = 140.5, 32.5                                                 # verdict
FS = 5.6
for (x, w), key in zip(COLS + [(VX, VW)], ["fig13.col.step", "fig13.col.check", "fig13.col.result", "fig13.col.verdict"]):
    textmm(fig, x + 1, y + 0.6, tt(key), size=5.9, color=INK2, fontweight="bold")
y += 4.2
hline(fig, 1, W - 1, y, color=INK, lw=0.6)
y += 0.4
STEPS = [(1, "H1", "14a", "no"), (2, "H1", "14b", "yes"), (3, "H2", "14b, c", "part"), (4, "H2", "15", "why"), (5, "H2", "16a, b", "why"),
         (6, "H3", "16c, d", "why"), (7, "H3", "17", "part")]
for j, (s, h, f, kind) in enumerate(STEPS):
    yy = y + 1.6
    x0 = COLS[0][0] + 1
    h0 = block(fig, x0, yy, "%d  %s" % (s, tt("fig13.s%d" % s)), COLS[0][1] - 2, 6.2, weight="bold") + 0.8
    h0 += block(fig, x0, yy + h0, tt("fig13.ref", h=tt("fig13." + h), f=f), COLS[0][1] - 2, 5.2, color=INK2) + 0.8
    h0 += block(fig, x0, yy + h0, tt("fig13.c%d" % s), COLS[0][1] - 2, FS)
    hs = [h0, block(fig, COLS[1][0] + 1, yy, tt("fig13.k%d" % s), COLS[1][1] - 2, FS, color=INK2),
          block(fig, COLS[2][0] + 1, yy, tt("fig13.r%d" % s), COLS[2][1] - 2, FS),
          block(fig, VX + 4.5, yy, tt("fig13.v%d" % s), VW - 4.5, FS, weight="bold")]
    marker(VX + 2, yy + 1.0, kind)
    rh = max(hs) + 3.2
    if j % 2 == 0:
        box(fig, 1, y, W - 2, rh, fc="#f7f7f7")
    if s == 7:
        box(fig, 1.3, y + 0.3, W - 2.6, rh - 0.6, ec=INK2, ls=(0, (3, 2)), lw=0.6)
    y += rh
hline(fig, 1, W - 1, y, color=INK, lw=0.6)
y += 2.2
kx = 1
for kind, key in [("yes", "fig13.key.yes"), ("no", "fig13.key.no"), ("part", "fig13.key.part"), ("why", "fig13.key.why")]:
    marker(kx + 1.5, y + 1.1, kind, ms=3.6)
    kx += 3.4 + width_mm(fig, textmm(fig, kx + 3.4, y, tt(key), size=5.6, color=INK2)) + 4.5
tx = textmm(fig, kx + 6.2, y, tt("fig13.key.prov"), size=5.6, color=INK2)
if kx + 6.2 + width_mm(fig, tx) > W - 1:                             # no room: the frame key goes to a second line
    tx.remove()
    kx, y = 1, y + 3.6
    textmm(fig, kx + 6.2, y, tt("fig13.key.prov"), size=5.6, color=INK2)
box(fig, kx, y - 0.1, 5.0, 2.6, ec=INK2, ls=(0, (3, 2)), lw=0.6)
y += 6.5

# ---------------------------------------------------------------- (c) answers and open questions
y = heading(fig, 1, y, "c", tt("fig13.c"), W - 2)
heights = []
for i, kind in enumerate(["no", "part", "part"]):
    marker(HX[i] + 3.0, y + 4.1, kind)
    h1 = block(fig, HX[i] + 5.5, y + 3, tt("fig13.h%d.name" % (i + 1)), HW - 7, 6.0, weight="bold")
    heights.append(h1 + 1.2 + block(fig, HX[i] + 5.5, y + 3 + h1 + 1.2, tt("fig13.a%d" % (i + 1)), HW - 7, 5.8))
hb = max(heights) + 4.0
for i in range(3):
    box(fig, HX[i], y + 1, HW, hb, ec=AXIS, lw=0.6, rounded=True)
y = y + 1 + hb + 4
textmm(fig, 1, y, tt("fig13.open"), size=6.4, fontweight="bold")
y += 4.0
for i in range(3):
    textmm(fig, 1.5, y, "%d" % (i + 1), size=5.8, color=INK2, fontweight="bold")
    y += block(fig, 5, y, tt("fig13.o%d" % (i + 1)), W - 6, 5.8, color=INK2) + 1.2

finish(fig, FIGS, "fig13_chain_overview")
print("fig13 written; height used %.0f of %d mm; rule-based CA below 0 for %s; neural CA better in %s of %d; removed %.5f, neighbour off %.4f"
      % (y, H, BELOW, WINS.tolist(), N_SPLITS, RM_MAX, NB_MAX))
