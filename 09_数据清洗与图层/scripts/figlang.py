"""Language of the figure text and where the figures are written.

English by default. Arguments on the command line of a figure script:
  zh    Chinese text (second column of figtext.TEXT); files go to figures/zh/ with names ending _zh
  bare  no title and finding above the drawing (for the submitted paper, where they go in the caption); files go to figures/bare/
Data and drawing code are the same in every case."""
import os
import re
import sys
from figstyle import plt, save, header, notes
from figtext import TEXT

LANG = "zh" if "zh" in sys.argv[1:] else "en"
BARE = "bare" in sys.argv[1:]
if LANG == "zh":
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial"]


def t(key, *values):
    s = TEXT[key][LANG == "zh"]
    return s % values if values else s


def finish(fig, figs_dir, name, title_values=(), finding_values=()):
    """Add the title and the finding of figure `name` (keys name.title, name.finding) and write png and pdf."""
    key = name.split("_")[0]
    if not BARE:
        header(fig, t(key + ".title", *title_values), t(key + ".finding", *finding_values), cjk=LANG == "zh")
    d = os.path.join(figs_dir, *(["bare"] if BARE else []), *(["zh"] if LANG == "zh" else []))
    os.makedirs(d, exist_ok=True)
    save(fig, d, name + ("_zh" if LANG == "zh" else ""))


def note(fig, x, y, width, *paragraphs):
    """Notes wrapped to `width` (figure fraction), from (x, y) downwards."""
    notes(fig, x, y, width, paragraphs, cjk=LANG == "zh")


def layer_name(row):
    """Name of a layer as written in data/layer_catalogue.csv."""
    return row.label_cn if LANG == "zh" else nice(row.label)


def nice(s):
    """Catalogue labels as shown on figures: en dash in number ranges, 'observed' for 'met'."""
    return re.sub(r"(\d)-(\d)", "\\1–\\2", s).replace("Made Ground met", "Made Ground observed")
