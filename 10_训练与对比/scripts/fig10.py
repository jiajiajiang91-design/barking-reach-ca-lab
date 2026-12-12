"""Figure 10: the loss during training, the map of one fit as training proceeds, and the two cellular automata step by step at prediction.

Reads data/cv_curves.csv, cv_fits.csv, learning_snapshots.npz, ca_steps.npz, splits.csv, targets.csv.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig10.py [zh] [bare]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figbase import *

CV = pd.read_csv(os.path.join(DATA, "cv_curves.csv"))
SNAP = np.load(os.path.join(DATA, "learning_snapshots.npz"))
STEPS = np.load(os.path.join(DATA, "ca_steps.npz"))
FIT_GREY = "#9a9a9a"
H = 200                                                        # generous: the blank strip at the bottom is cropped when saving
fig = new(H)

cv = CV[(CV.scheme == "random") & (CV.variant == "nca")]
best = FITS[(FITS.scheme == "random") & (FITS.variant == "nca")].best_iteration
n_fit, kept_median = len(best), int(best.median())
assert n_fit == cv.groupby(["repeat", "fold", "init"]).ngroups
roles = SP[SP.scheme == "random"].groupby(["repeat", "fold", "role"]).size().unstack()
rule_steps = int(STEPS["rule_steps"])

# ---------------------------------------------------------------- (a) loss during training
curve = {}
SERIES = (("loss_hidden", FIT_GREY, "fig10.fit", "-"), ("loss_val", INK, "fig10.val", (0, (3, 1.6))), ("loss_test", INK, "fig10.test", "-"))
band = {}
for col, c, key, ls in SERIES:
    g = cv.groupby("iteration")[col]
    keep = g.count()[g.count() >= n_fit / 2].index
    curve[col], band[col] = g.median()[keep], (g.quantile(0.25)[keep], g.quantile(0.75)[keep])
last = curve["loss_val"].index.max()
low = sorted((int(curve["loss_val"].idxmin()), kept_median))   # lowest point of the median curve, median of the iterations kept
ya = heading(fig, 1, 2, "a", t("fig10.a", *low), 62, t("fig10.a.sub", n_fit))
ax = axmm(fig, 11, ya + 1, 50, 27)
for col, c, key, ls in SERIES:
    ax.fill_between(curve[col].index, *band[col], color=c, alpha=0.10, lw=0)
    ax.plot(curve[col].index, curve[col], color=c, lw=1.1, ls=ls, label=t(key, int(CFG["hide_frac"] * 100)) if key == "fig10.fit" else t(key))
ymax = max(2.75, float(curve["loss_val"].max()) * 1.15)
ax.axvline(kept_median, color=INK, lw=0.6, ls=(0, (1, 1.5)))
ax.text(kept_median + 6, 0.05 * ymax, t("fig10.kept", kept_median), fontsize=5.6, color=INK, va="bottom", linespacing=1.15)
ax.set_ylim(0, ymax)
ax.set_xlim(0, max(250, int(last)))
ax.set_xlabel(t("fig10.x"))
ax.set_ylabel(t("fig10.y"))
ax.grid(axis="y", color=GRID, lw=0.5)
ax.set_axisbelow(True)
ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
ax.legend(loc="upper right", fontsize=5.4, handlelength=2.2, labelspacing=0.3, borderpad=0.2, frameon=True, facecolor="white", edgecolor="none", framealpha=1)
ya_end = para(fig, 1, ya + 37.5, t("fig10.a.note", roles.fit.min(), roles.fit.max(), roles.validation.min(), roles.test.min(), roles.test.max(), kept_median), 62)

# ---------------------------------------------------------------- (b) the map of one fit as training proceeds
x0 = 70
kept = int(SNAP["best_iter"])
ITER = [0, 10, 30, 80, 200]
if kept not in ITER:
    rep_idx = int(np.argmin([abs(it - kept) for it in ITER[1:-1]])) + 1
    ITER[rep_idx] = kept
te = SNAP["test"]
yb = heading(fig, x0, 2, "b", t("fig10.b", kept), W - x0 - 1, t("fig10.b.sub", len(te), n_fit, best.min(), best.max()))
mw = 16.0
mh = mw * MAP_RATIO
for i, it in enumerate(ITER):
    a = axmm(fig, x0 + i * (mw + 2.0), yb + 6.5, mw, mh)
    snap_arr = SNAP["iter_%d" % it] if ("iter_%d" % it) in SNAP else SNAP["iter_best"]
    im = site_map(a, snap_arr[:, 0], SEQ, *AS_RANGE, zones=False)
    a.scatter(T.easting[te], T.northing[te], s=7, c=Y[te, 0], cmap=SEQ, vmin=AS_RANGE[0], vmax=AS_RANGE[1], edgecolor=INK, linewidth=0.35, zorder=6)
    a.text(0.5, 1.02, t("fig10.iter.kept" if it == kept else "fig10.iter", it), transform=a.transAxes, ha="center", va="bottom", fontsize=5.8, color=INK,
           fontweight="bold" if it == kept else "normal", linespacing=1.1)
    if it == kept:
        a.add_patch(Rectangle((0, 0), 1, 1, transform=a.transAxes, fill=False, ec=INK, lw=0.8, clip_on=False))
cbar(fig, im, x0, yb + 6.5 + mh + 2.5, 34, t("as.bar"), *AS_TICKS)
yc = max(ya_end, yb + 6.5 + mh + 11) + 3

# ---------------------------------------------------------------- (c) the two automata at prediction, step by step
yc = heading(fig, 1, yc, "c", t("fig10.c"), W - 2, t("fig10.c.sub", len(T)))
cells = M[SOIL]
far = np.sqrt((cells.easting.to_numpy()[:, None] - T.easting.to_numpy()[None]) ** 2 + (cells.northing.to_numpy()[:, None] - T.northing.to_numpy()[None]) ** 2).min(1).max()
assert CFG["steps"] * 5 > far
mw2 = 15.0
mh2 = mw2 * MAP_RATIO
xi, xr = 9, 43                                                 # input map | rows of steps
textmm(fig, 1, yc + 1.5, t("fig10.in"), size=6.2, fontweight="bold")
a = axmm(fig, xi, yc + 6, mw2, mh2)
G.base(a, zones=False)
a.set_ylim(G.extent[2] - 12, G.extent[3] + 12)
a.set_xlim(G.extent[0] - 12, G.extent[1] + 12)
a.scatter(T.easting, T.northing, s=5, c=Y[:, 0], cmap=SEQ, vmin=AS_RANGE[0], vmax=AS_RANGE[1], edgecolor=INK, linewidth=0.25, zorder=6)
yn = para(fig, 1, yc + 6 + mh2 + 2, t("fig10.in.note", len(T), len(LAYERS)), 36)
cbar(fig, im, 1, yn + 1.5, 34, t("as.bar"), *AS_TICKS)
fig.legend([Rectangle((0, 0), 1, 1, fc=SITE_FILL, ec=AXIS, lw=0.4), Rectangle((0, 0), 1, 1, fc=STRUCT)], [t("k.none"), t("k.struct")], loc="upper left",
           bbox_to_anchor=(1 / W, 1 - (yn + 10.5) / H), fontsize=5.5, handletextpad=0.4, handlelength=1.4, handleheight=0.7, borderpad=0, borderaxespad=0, labelspacing=0.4)

y = yc + 1.5
for m in ("nca", "rule_ca"):
    chip = axmm(fig, xr, y, 1.6, 3.0)
    chip.set_facecolor(COL[m])
    chip.set_xticks([])
    chip.set_yticks([])
    for sp in chip.spines.values():
        sp.set_visible(False)
    n_steps = CFG["steps"] if m == "nca" else rule_steps
    head = wrapped(fig, t("m." + m) + t("fig10.row." + m, n_steps), W - xr - 5, 5.9)
    textmm(fig, xr + 2.8, y - 0.1, head, size=5.9, linespacing=1.22)
    y += max(lines_mm(head, 5.9), 3.0) + 4.6
    step_list = STEPS["steps"] if m == "nca" else (STEPS["rule_steps_shown"] if "rule_steps_shown" in STEPS else STEPS["steps"])
    for i, st in enumerate(step_list):
        a = axmm(fig, xr + i * (mw2 + 2.0), y, mw2, mh2)
        if m == "nca":
            site_map(a, STEPS["nca"][i][:, 0], SEQ, *AS_RANGE, zones=False)
        elif "rule_val" in STEPS:
            site_map(a, STEPS["rule_val"][i][:, 0], SEQ, *AS_RANGE, zones=False)
        else:
            src = STEPS["rule_src"][i]
            site_map(a, np.where(src >= 0, Y[np.maximum(src, 0), 0], np.nan), SEQ, *AS_RANGE, zones=False)
        a.text(0.5, 1.02, t("fig10.step", min(int(st), n_steps)), transform=a.transAxes, ha="center", va="bottom", fontsize=5.8, color=INK)
    if m == "nca":
        para(fig, xr + 6 * (mw2 + 2.0) + 1, y + 2, t("fig10.steps.note", CFG["steps"], CFG["steps"] * 5, len(T), round(far)), W - (xr + 6 * (mw2 + 2.0)) - 2)
    y += mh2 + 4

finish(fig, FIGS, "fig10_learning", (), (n_fit, kept_median, best.min(), best.max(), CFG["steps"], rule_steps))
print("fig10 written; fits %d, kept median %d (%d-%d), snapshot kept %d, farthest cell %.1f m" % (n_fit, kept_median, best.min(), best.max(), kept, far))
