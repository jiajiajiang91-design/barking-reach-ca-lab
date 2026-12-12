"""Shared by the figure scripts fig13–fig17 (figures 13-17, the verification chain): text table, number formatting, drawing helpers.

Everything of figbase.py (tables, method colours, helpers) is available after `from chainbase import *`.
Text: figtext_chain.py, with named placeholders filled by the scripts from the check files."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figbase
from figbase import *
from figtext_chain import TEXT_CHAIN
from matplotlib.lines import Line2D
assert not set(TEXT) & set(TEXT_CHAIN)
TEXT.update(TEXT_CHAIN)

C27 = os.path.join(D_LAYERS, "checks")
R = SC[SC.scheme == "random"]                                       # the 15 random splits
N_SPLITS = R.groupby(["repeat", "fold"]).ngroups
N_REPEATS = R["repeat"].nunique()
assert N_SPLITS == 15 and N_REPEATS == 3

# ---------------------------------------------------------------- the check files behind the seven steps
NS = pd.read_csv(os.path.join(C27, "03_noise_by_scale.csv")).set_index("variable")           # step 1
WH = pd.read_csv(os.path.join(C27, "05_within_hole_variance.csv")).set_index("variable")    # step 6
CELLS = pd.read_csv(os.path.join(D_LAYERS, "data", "cells_clean.csv"))                            # 2020 locations: level, black ash fill
SAMPLES = pd.read_csv(os.path.join(D_LAYERS, "data", "samples_clean.csv"))                        # 2020 samples
RM = pd.read_csv(os.path.join(CHECKS, "05_samples_removed.csv"))                             # step 4
IMP = pd.read_csv(os.path.join(CHECKS, "05_importance.csv"))
NB = pd.read_csv(os.path.join(CHECKS, "08_no_neighbour.csv"))
SENS = pd.read_csv(os.path.join(CHECKS, "07_sensitivity.csv"))                               # step 5
DEC = pd.read_csv(os.path.join(CHECKS, "09_decision.csv"))                                   # step 7
SETTINGS = pd.read_json(os.path.join(CHECKS, "01_settings.json"), typ="series")

# step 1: nearest two locations in a zone against any two (CN left out of the drawing: mostly below the detection limit)
DRAWN = ["As", "Pb", "BaP", "TPH"]
SPACING = int(round(NS.nearest_distance_median_m.iloc[0]))
assert NS.nearest_distance_median_m.nunique() == 1 and NS.n_nearest.nunique() == 1 and NS.n_same_zone.nunique() == 1
PADJ = NS.p_nearest_adjusted_over_5_variables

# steps 2-3: rule-based CA against the baseline; neural CA against the rule-based CA
PR = PAIRS[(PAIRS.scheme == "random") & (PAIRS.method == "nca") & (PAIRS.against == "rule_ca")].set_index("outcome")
BELOW = [k for k in SCORE_ROWS if SKILL.loc["rule_ca", k] < 0]
WINS = PR.splits_where_method_is_better[BELOW] if len(BELOW) else PR.splits_where_method_is_better

# step 4: change of the mean error reduction (over the 15 splits) when the measured values are removed at prediction
REL = pd.read_csv(os.path.join(CHECKS, "05_full_model_reliance.csv")).set_index("metric").value
RM_CHANGE = {}
for k in SCORE_ROWS:
    base = R[(R.method == "nca") & (R.outcome == k)].set_index(["repeat", "fold"]).score_site
    d = RM.set_index(["repeat", "fold"])["score_change_" + k]
    RM_CHANGE[k] = float((-d / base.reindex(d.index)).mean())
RM_MAX = max(abs(v) for v in RM_CHANGE.values())
NB_MAIN = NB[NB.setting.str.startswith("main run:")].iloc[0]
NB_OFF = NB[NB.setting == "neighbour exchange switched off"].iloc[0]
NB_WINS = NB[NB.row.str.startswith("number of splits")].iloc[0]
NB_MAX = max(abs(NB_MAIN[k] - NB_OFF[k]) for k in SCORE_ROWS)
IMP_NCA = IMP[IMP.method == "nca"].set_index("layer").level.sort_values(ascending=False)
assert all(abs(NB_MAIN[k] - SKILL.loc["nca", k]) < 1e-4 for k in SCORE_ROWS)          # the rerun main setting equals script 03

# step 5: other settings of the neural CA, leaf sizes of the random forest
SENS_CA = SENS[SENS.model == "neural CA"]
ALT = SENS_CA[SENS_CA.setting != "main run"]
assert len(ALT) == 6
assert abs(SENS_CA[SENS_CA.setting == "main run"].level.iloc[0] - SKILL.loc["nca", "level"]) < 1e-4

# step 6: share of the variance between holes; black ash fill at the 2020 locations
SHARE = WH.share_between_holes
H2 = int(WH.holes_with_two_or_more_samples.iloc[0])
CN_BDL_SAMPLES = float((SAMPLES[(SAMPLES.strata == "MG") & SAMPLES.CN.notna()].CN_bdl == 1).mean())
ASH = CELLS.groupby("level").black_ashy_mg.agg(["sum", "count"]).astype(int)                 # level 0 low, 1 medium, 2 high
ASSOC = pd.read_csv(os.path.join(C27, "08_associations.csv"))
ASH_LEVEL = ASSOC[(ASSOC.variable == "obs_black_ash") & (ASSOC.indicator == "level")].iloc[0]  # Spearman, all locations and within zones
assert H2 == 32 and SHARE["CN"] == 0 and ASH["count"].sum() == 117 and tuple(ASH.loc[2]) == (14, 16)
assert ASH_LEVEL.n == 117 and ASH_LEVEL.observable_within_zone_at_0p05 == "no"

# step 7: remediation decision
DECI = DEC.set_index(["definition", "method", "catch_at_least"])
TRAINED_AND_ZONE = METHODS
NO_MISS = [DECI.loc[(d, m, 1.0)].site_share_of_soil for d in ("park", "park_asb") for m in TRAINED_AND_ZONE]
PARK90_HA = [DECI.loc[("park", m, 0.9)].site_ha_treated for m in TRAINED_AND_ZONE]
PARK90_SHARE = [DECI.loc[("park", m, 0.9)].site_share_of_soil for m in TRAINED_AND_ZONE]
ASB90_SHARE = [DECI.loc[("park_asb", m, 0.9)].site_share_of_soil for m in TRAINED_AND_ZONE]
ALL_SOIL = DEC[DEC.method == "cover every soil cell"].iloc[0]


def tt(key, **kw):
    """Text of `key` in the current language, placeholders filled from kw."""
    s = TEXT[key][ZH]
    return s % kw if kw else s


def fill(key, **kw):
    """Fill the placeholders of `key` in both languages (for the title and finding written by finish)."""
    TEXT[key] = tuple(s % kw for s in TEXT[key])


def pct(v):
    """Share as a whole per cent, halves rounded up (0.665 -> 67)."""
    return int(np.floor(100 * v + 0.5))


_wrapped = figbase.wrapped


def wrapped(fig, s, width, size, weight="normal", balance=True):
    """As figbase.wrapped, but a sign or multiplication mark is not left at the end of a line (Chinese breaks between characters)."""
    lines = _wrapped(fig, s, width, size, weight, balance).split("\n")
    for i in range(len(lines) - 1):
        if lines[i] and lines[i][-1] in "+−×" and lines[i + 1]:
            lines[i], lines[i + 1] = lines[i][:-1].rstrip(), lines[i][-1] + lines[i + 1]
    return "\n".join(lines)


figbase.wrapped = wrapped                                           # heading() and para() use it too


def new300(height):
    fig = new(height)
    fig.set_dpi(300)                                                # text is measured at the resolution it is saved at
    return fig


def height_mm(fig, artist):
    return artist.get_window_extent(fig.canvas.get_renderer()).height / fig.dpi / MM


def width_mm(fig, artist):
    return artist.get_window_extent(fig.canvas.get_renderer()).width / fig.dpi / MM


def block(fig, x, y, s, width, size, color=INK, weight="normal", spacing=1.25, **kw):
    """Wrapped text from (x, y) mm; returns its drawn height in mm."""
    s = wrapped(fig, s, width, size, weight=weight, balance=False)
    return height_mm(fig, textmm(fig, x, y, s, size=size, color=color, fontweight=weight, linespacing=spacing, **kw))


def box(fig, x, y, w, h, fc="none", ec="none", ls="-", lw=0.6, rounded=False):
    """Rectangle in mm from the top-left corner of the figure."""
    H = fig.get_figheight() / MM
    style = "round,pad=0,rounding_size=%f" % (0.8 / W) if rounded else "square,pad=0"
    fig.add_artist(FancyBboxPatch((x / W, 1 - (y + h) / H), w / W, h / H, boxstyle=style, transform=fig.transFigure,
                                  fc=fc, ec=ec, ls=ls, lw=lw, mutation_aspect=W / H))


def hline(fig, x0, x1, y, color=AXIS, lw=0.6, **kw):
    H = fig.get_figheight() / MM
    fig.add_artist(Line2D([x0 / W, x1 / W], [1 - y / H, 1 - y / H], transform=fig.transFigure, color=color, lw=lw, **kw))


def range_dot(ax, values, y, color, marker, ms=3.6, mfc=None, lw=0.7, label=None, z=4):
    """Mean of `values` as a marker, lowest to highest as a line."""
    ax.plot([values.min(), values.max()], [y, y], color=color, lw=lw, alpha=0.55, solid_capstyle="butt")
    ax.plot(values.mean(), y, marker, color=color, ms=ms, mfc=mfc if mfc is not None else color, mec=color if mfc is not None else "white",
            mew=0.6 if mfc is not None else 0.35, label=label, zorder=z, ls="none")


def zero_line(ax, size=5.6):
    """Vertical line at 0 (the baseline), labelled above the axes."""
    ax.axvline(0, color=INK, lw=0.7)
    ax.text(0, 1.0, t("m.site"), transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=size, color=INK)
