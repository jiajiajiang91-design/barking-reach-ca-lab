"""28  Assemble the per-cell drawing layers and write the summary checks.

Inputs : checks/drawings_work/cells_d04.csv, cells_d05.csv, cells_d06.csv, cells_bb17.csv (from 24–27)
Outputs: data/archive_drawings_cells.csv            one row per grid cell, raw classes / values
         checks/drawings_class_counts.csv            cells per class for every layer
         checks/drawings_crosstabs.txt               plausibility cross-tabulations between the drawings and the Arup zone
         checks/drawings_d03_overlay_bgs_holes.png   registration check: BGS log coordinates over the Drawing 3 symbols
         checks/drawings_run_log.txt                 file sizes / hashes of the outputs of this run
Run: D:/anaconda3/python.exe -X utf8 -I scripts/28_assemble_drawings.py
"""
import os, json, hashlib, importlib.util
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("drawings_lib", os.path.join(HERE, "drawings_lib.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)

g = L.grid()
out = g[["cell_id"]].copy()
for f in ("cells_d04.csv", "cells_d05.csv", "cells_d06.csv", "cells_bb17.csv"):
    t = pd.read_csv(os.path.join(L.WORK, f), keep_default_na=False)
    assert (t.cell_id == out.cell_id).all(), f
    out = out.merge(t.drop(columns=[c for c in t.columns if c.endswith("_check")]), on="cell_id", how="left", validate="1:1")
assert len(out) == len(g) == 6843 and not out.isna().any().any()
os.makedirs(os.path.join(L.ROOT, "data"), exist_ok=True)
dst = os.path.join(L.ROOT, "data", "archive_drawings_cells.csv")
out.to_csv(dst, index=False)

LAYERS = dict(d4_excav_depth_m="ordered", d4_excav_depth_max_m="ordered", d5_structure="category", d6_landuse="category",
              d6_infilled="yes-no", d6_hatch_any="yes-no", d6_rail_1916="yes-no", d6_rail_1939="yes-no", d6_rail_1966="yes-no",
              bb_fill_age="category", bb_excav_2_4m="yes-no")
rows = []
for c, typ in LAYERS.items():
    for k, n in out[c].value_counts().items():
        rows.append(dict(layer=c, type=typ, **{"class": k}, cells=int(n), area_ha=round(n * 25 / 1e4, 3)))
CC = pd.DataFrame(rows)
CC.to_csv(os.path.join(L.CHK, "drawings_class_counts.csv"), index=False)
print(CC.to_string(index=False))

lines = []
z = g.zone
for a, b in (("d6_infilled", None), ("bb_fill_age", None), ("d4_excav_depth_m", "bb_excav_2_4m"), ("d4_excav_depth_m", "d5_structure_any"),
             ("d6_infilled", "bb_fill_age"), ("bb_excav_2_4m", "bb_fill_age")):
    out["d5_structure_any"] = (out.d5_structure != "none").astype(int)
    ct = pd.crosstab(out[a], z if b is None else out[b])
    lines.append("== %s  x  %s (cells) ==" % (a, "Arup zone (06_网格与起始状态/data/grid_cells.csv)" if b is None else b))
    lines.append(ct.to_string()); lines.append("")
out.drop(columns="d5_structure_any", inplace=True)
lines.append("These tables only compare the drawing layers with each other and with the Arup zone. No contamination data is used.")
open(os.path.join(L.CHK, "drawings_crosstabs.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))

# ---- Drawing 3: BGS log coordinates drawn over the historical hole symbols (registration check, 23)
im, meta = L.load_mosaic("D03_Image_3")
P = np.array(json.load(open(os.path.join(L.CHK, "drawings_registration_arup.json")))["frame_1to3000"]["matrix"])
H = pd.read_csv(os.path.join(L.CHK, "drawings_registration_arup_d03_holes.csv"))
d3 = L.load_vector("D03")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
cx, cy = L.bng_to_px(meta, P, g.easting.to_numpy(), g.northing.to_numpy())
c0, c1, r0, r1 = int(cx.min()) - 80, int(cx.max()) + 80, int(cy.min()) - 80, int(cy.max()) + 80
fig = plt.figure(figsize=((c1 - c0) * 0.7 / 100, (r1 - r0) * 0.7 / 100), dpi=100)
ax = fig.add_axes([0, 0, 1, 1])
ax.imshow(im[r0:r1, c0:c1].astype(np.uint8), extent=[c0, c1, r1, r0])
sx, sy = L.bng_to_px(meta, P, H.E_drawing.to_numpy(), H.N_drawing.to_numpy())
bx, by = L.bng_to_px(meta, P, H.E_bgs.to_numpy(), H.N_bgs.to_numpy())
ax.plot(sx, sy, "o", mfc="none", mec="magenta", ms=9, mew=1.2, label="Drawing 3 symbol centre (vector glyph)")
ax.plot(bx, by, "x", color="blue", ms=8, mew=1.5, label="coordinate printed on the BGS log (folder 04, data/bgs_holes.csv)")
for x, y, s in zip(bx, by, H.bgs_key):
    ax.text(x + 8, y - 8, s, fontsize=7, color="blue")
B = L.boundary_bng(); qx, qy = L.bng_to_px(meta, P, B[:, 0], B[:, 1])
ax.plot(np.r_[qx, qx[:1]], np.r_[qy, qy[:1]], color="red", lw=0.8, ls="--", label="site boundary (registered)")
ax.set_xlim(c0, c1); ax.set_ylim(r1, r0); ax.axis("off"); ax.legend(loc="upper left", fontsize=7, title="Drawing 3 registration check", title_fontsize=7)
fig.savefig(os.path.join(L.CHK, "drawings_d03_overlay_bgs_holes.png"), dpi=100); plt.close(fig)

# ---- run log
log = ["run order: 21 (pypdf interpreter), 22, 23, 24, 25, 26, 27, 28 (anaconda interpreter)", ""]
for rel in ["data/archive_drawings_cells.csv", "checks/drawings_registration_arup.json", "checks/drawings_bb17_registration.json",
            "checks/drawings_class_counts.csv", "checks/drawings_work/cells_d04.csv", "checks/drawings_work/cells_d05.csv",
            "checks/drawings_work/cells_d06.csv", "checks/drawings_work/cells_bb17.csv"]:
    p = os.path.join(L.ROOT, rel)
    b = open(p, "rb").read()
    log.append("%-48s %9d bytes  sha256 %s" % (rel, len(b), hashlib.sha256(b).hexdigest()[:16]))
log.append("")
log.append("rows %d, columns: %s" % (len(out), ", ".join(out.columns)))
open(os.path.join(L.CHK, "drawings_run_log.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
print("\n".join(log))
