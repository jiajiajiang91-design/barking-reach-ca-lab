"""Figure 9: the input layers, the held-out test, the four methods, and the two cellular automata side by side.

Reads data/input_channels.csv, model_inputs.csv, splits.csv, targets.csv, ca_steps.npz and the settings in mlcommon.CFG.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/fig09.py [zh] [bare]
"""
import os
import sys
from matplotlib.legend_handler import HandlerTuple
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figbase import *

H = 195                                                        # generous: the blank strip at the bottom is cropped when saving
fig = new(H)
n_ch = int(CH.included.sum())
n_weights = nca_weight_count(n_ch, CFG)
rule_steps = int(np.load(os.path.join(DATA, "ca_steps.npz"))["rule_steps"])

# ---------------------------------------------------------------- (a) the input layers
panel(fig, 1, 3, "a", t("fig09.a", len(LAYERS)), t("fig09.a.sub"))
tw = (W - 2) / len(LAYERS) - 1.0
th = tw * MAP_RATIO
LANDUSE = [CAT[1], CAT[2], CAT[3], CAT[0]]
for i, l in enumerate(LAYERS):
    ax = axmm(fig, 1 + i * (tw + 1.0), 10, tw, th)
    cols = CH[(CH.layer == l) & (CH.included == 1) & (CH.kind != "flag")].channel.tolist()
    if l == "zone":
        assert [c.replace("zone_", "") for c in cols] == ["north", "central", "texaco", "breach"]
        site_map(ax, np.argmax(M[cols].to_numpy(), 1).astype(float), ListedColormap(ZONE_TINT), 0, 3, zones=False)
    elif len(cols) > 1:                                        # categorical: one colour per class
        v = np.where(M[cols].to_numpy().max(1) > 0, np.argmax(M[cols].to_numpy(), 1) + 1.0, np.nan)
        site_map(ax, v, ListedColormap(LANDUSE[:len(cols)]), 1, len(cols), zones=False)
    else:
        v = M[cols[0]].to_numpy(float)
        flag = CH[(CH.layer == l) & (CH.kind == "flag") & (CH.included == 1)].channel.tolist()
        if flag:                                               # cells where the source gives no value
            v = np.where(M[flag[0]].to_numpy() == 1, v, np.nan)
        binary = CH[CH.channel == cols[0]].kind.iloc[0] == "yes-no"
        site_map(ax, np.where(v > 0, 1.0, np.nan) if binary else v, ListedColormap([INFILL if l == "d6_infilled" else BLUES[4]]) if binary else SEQ, 0, 1, zones=False)
    name = t("fig09.landuse", len(cols)) if l == "d6_landuse" else layer_name(l)
    ax.text(0.5, -0.03, wrapped(fig, name, tw + (1.4 if ZH else 0.9), 5.2, balance=False), transform=ax.transAxes, ha="center", va="top", fontsize=5.2, color=INK, linespacing=1.08)
ky = 10 + th + 11.5                                            # key of the small maps, two rows
kax = axmm(fig, 1, ky, 13, 1.5)
kax.imshow(np.linspace(0, 1, 64)[None, :], cmap=SEQ, aspect="auto")
kax.axis("off")
textmm(fig, 15.2, ky + 0.75, t("fig09.k.cont"), size=5.6, va="center")
ky += 3.6
fig.legend([Rectangle((0, 0), 1, 1, fc=BLUES[4]), Rectangle((0, 0), 1, 1, fc=INFILL), tuple(Rectangle((0, 0), 1, 1, fc=c) for c in ZONE_TINT), tuple(Rectangle((0, 0), 1, 1, fc=c) for c in LANDUSE),
            Rectangle((0, 0), 1, 1, fc=SITE_FILL, ec=AXIS, lw=0.4), Rectangle((0, 0), 1, 1, fc=STRUCT)],
           [t("fig09.k.binary"), t("fig09.k.infilled"), t("fig09.k.zone"), t("fig09.k.landuse"), t("fig09.k.no"), t("k.struct")],
           loc="center left", bbox_to_anchor=(1 / W, 1 - (ky + 0.75) / H), ncol=6, fontsize=5.6, handlelength=2.0, handleheight=0.7, handletextpad=0.4, columnspacing=1.4, borderpad=0, borderaxespad=0,
           handler_map={tuple: HandlerTuple(ndivide=None, pad=0)})

# ---------------------------------------------------------------- (b) the held-out test
y0 = ky + 8
d = SP[(SP.scheme == "random") & (SP.repeat == 1) & (SP.fold == 1)].merge(T[["cell_id", "easting", "northing"]], on="cell_id")
count = d.role.value_counts()
held = SP[SP.role == "test"].groupby(["scheme", "repeat", "fold"]).size()
panel(fig, 1, y0, "b", t("fig09.b"), t("fig09.b.sub", len(T), len(held)))
ax = axmm(fig, 1, y0 + 9, 27, 27 * MAP_RATIO)
G.base(ax)
ax.set_ylim(G.extent[2] - 12, G.extent[3] + 12)
ax.set_xlim(G.extent[0] - 12, G.extent[1] + 12)
ROLE = {"fit": ("#9a9a9a", "o", 5, "white", 0.3), "validation": ("white", "s", 6, INK, 0.5), "test": (INK, "D", 7, "white", 0.3)}
handles = []
for r, (c, mk, sz, ec, ew) in ROLE.items():
    k = d[d.role == r]
    ax.scatter(k.easting, k.northing, s=sz, marker=mk, facecolor=c, edgecolor=ec, linewidth=ew, zorder=6)
    handles.append(plt.Line2D([0], [0], marker=mk, ls="", mfc=c, mec=ec, mew=ew, ms=3.6))
G.scalebar(ax, x=G.extent[0] + 5, y=G.extent[2] - 14)
G.north(ax)
ax.legend(handles + [zone_key()], [t("fig09.fit", count["fit"]), t("fig09.val", count["validation"]), t("fig09.test", count["test"]), t("map.zone_line")],
          loc="upper left", bbox_to_anchor=(1.02, 0.99), fontsize=5.8, handletextpad=0.2, labelspacing=0.75, borderpad=0)
note_b = wrapped(fig, t("fig09.b.note", len(T), count["fit"], count["validation"], count["test"]), 33, 5.6)
textmm(fig, 30.5, y0 + 34, note_b, size=5.6, color=INK2)
textmm(fig, 30.5, y0 + 36.5 + lines_mm(note_b, 5.6, 1.28), wrapped(fig, t("fig09.outcomes", NC, len(BIN)), 33, 5.6), size=5.6, color=INK2)

# ---------------------------------------------------------------- (c) the four methods
x0, cw = 66.0, 107.0
ax = axmm(fig, x0, y0 - 2, cw, 42.4)
ax.set_xlim(0, cw)
ax.set_ylim(42.4, 0)
ax.axis("off")
ax.text(0, 2, "(c)  " + t("fig09.c"), fontsize=7.5, color=INK, va="center")
XC = [0, 33, 47, 61, 72]                                       # method | rule | layers | neighbours | value of a cell
for x, k in zip(XC[1:], ("fig09.c.rule", "fig09.c.layers", "fig09.c.neigh", "fig09.c.value")):
    ax.text(x, 8.2, t(k), fontsize=5.6, color=INK2, va="bottom", linespacing=1.15)
ax.plot([0, cw], [9, 9], color=AXIS, lw=0.6)
TRAINED = {"site": False, "zone": False, "rule_ca": False, "rf": True, "nca": True}
for i, m in enumerate(["site"] + METHODS):
    yy = 12.3 + i * 6.4
    ax.add_patch(Rectangle((0, yy - 1.5), 1.6, 3.0, fc=COL.get(m, INK), ec="none"))
    ax.text(2.8, yy, t("m." + m), fontsize=6.2, color=INK, va="center", fontweight="bold")
    ax.text(XC[1], yy, t("fig09.trained" if TRAINED[m] else "fig09.preset"), fontsize=5.8, color=INK, va="center")
    ax.text(XC[2], yy, t("fig09.all_layers", len(LAYERS)) if TRAINED[m] else t("fig09.no_layers" if m == "site" else ("fig09.preset_layers" if m == "rule_ca" else "fig09.zone_only")), fontsize=5.8, color=INK, va="center")
    ax.text(XC[3], yy, t("fig09.yes" if m in ("rule_ca", "nca") else "fig09.no"), fontsize=5.8, color=INK, va="center")
    ax.text(XC[4], yy, wrapped(fig, t("fig09.value." + m, *{"nca": (CFG["steps"],), "rf": (CFG["rf_trees"],)}.get(m, ())), cw - XC[4], 5.4), fontsize=5.4, color=INK, va="center", linespacing=1.15)
    ax.plot([0, cw], [yy + 3.2, yy + 3.2], color=GRID, lw=0.5)

# ---------------------------------------------------------------- (d) the two cellular automata, row by row
yd = y0 + 43.4
LX, CW2, GAP = 17.0, 44.5, 2.0                                 # row labels | two columns
RULE_TINT, NCA_TINT = "#fdf1e9", "#e8f1fd"

VALUES = {"state": ((), (CFG["state"], NC + len(BIN))), "read": ((), (len(LAYERS),)),
          "rule": ((), (CFG["hidden"], "{:,}".format(n_weights))), "out": ((rule_steps,), (CFG["steps"], NC + len(BIN), NC + len(BIN)))}
TEXTS = {row: [wrapped(fig, t("fig09.d.%s.%s" % (row, m), *VALUES[row][col]), CW2 - 3.2, 5.5) for col, m in enumerate(("rule_ca", "nca"))] for row in VALUES}
HEIGHT = {row: max(lines_mm(s, 5.5) for s in TEXTS[row]) + 2.4 for row in VALUES}
hd = 10.5 + sum(HEIGHT.values()) + 2.0 * (len(VALUES) - 1)      # the axes end with the last row of boxes
ax = axmm(fig, x0, yd, cw, hd)
ax.set_xlim(0, cw)
ax.set_ylim(hd, 0)
ax.axis("off")
ax.text(0, 2, "(d)  " + t("fig09.d"), fontsize=7.5, color=INK, va="center")


def box(col, y, h, text, tint, size=5.5):
    x = LX + col * (CW2 + GAP)
    ax.add_patch(FancyBboxPatch((x, y), CW2, h, boxstyle="round,pad=0,rounding_size=0.8", fc=tint, ec="none"))
    ax.text(x + 1.6, y + h / 2, text, ha="left", va="center", fontsize=size, color=INK, linespacing=1.22)


def down(col, y):
    x = LX + col * (CW2 + GAP) + CW2 / 2
    ax.add_patch(FancyArrowPatch((x, y), (x, y + 1.9), arrowstyle="-|>", mutation_scale=5, lw=0.6, color=INK2, shrinkA=0, shrinkB=0))


for col, m in enumerate(("rule_ca", "nca")):
    x = LX + col * (CW2 + GAP)
    ax.add_patch(Rectangle((x, 5.4), CW2, 1.0, fc=COL[m], ec="none"))
    ax.text(x, 8.3, t("m." + m) + t("fig09.d.head." + m), fontsize=6.4, color=INK, fontweight="bold", va="center")
y = 10.5
for k, row in enumerate(VALUES):
    h = HEIGHT[row]
    ax.text(0, y + h / 2, t("fig09.d." + row), fontsize=5.8, color=INK2, va="center", linespacing=1.2)
    box(0, y, h, TEXTS[row][0], RULE_TINT)
    box(1, y, h, TEXTS[row][1], NCA_TINT)
    if k < len(VALUES) - 1:
        down(0, y + h + 0.05)
        down(1, y + h + 0.05)
    y += h + 2.0
textmm(fig, x0, yd + y, wrapped(fig, t("fig09.train", int(CFG["hide_frac"] * 100), CFG["steps"]), cw, 5.6), size=5.6, color=INK2)

finish(fig, FIGS, "fig09_inputs_and_model", (), (len(LAYERS), len(T), held.min(), held.max()))
print("fig9 written; layers %d, channels %d, weights %d, rule steps %d" % (len(LAYERS), n_ch, n_weights, rule_steps))
