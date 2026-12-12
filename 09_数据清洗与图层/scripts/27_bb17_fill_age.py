"""27  Balfour Beatty plan "AREAS & DEPTHS OF EXCAVATION AND AGES OF FILL" (PRA_012.pdf p17, drawing 16152-10-BB-896
R03, original scale 1:1000; bilevel scan 2480 x 3508 px) -> cells.

Working image = the scan rotated 90 deg clockwise (3508 x 2480 px, text upright, north to the left).

Registration: the 7 northing and 4 easting National Grid lines printed on the plan.
  * values and approximate positions typed in data_input/drawings_bb17_gridlines.csv;
  * each line is refined on the scan: in bands along the line, the position with most long straight run pixels
    within +-SEARCH px of the seed; the straight line that passes within 2 px of most band positions is kept
    and fitted by least squares through those positions;
  * control points = the 28 intersections of the fitted lines; affine fit pixel -> BNG;
  * check: every grid line in turn is left out of the fit and its intersections are predicted.

Layers (class meanings from the plan's legend, quoted in data_input/drawings_bb17_legend_boxes.csv):
  bb_fill_age: hatch direction. Straight hatch runs at +45 / -45 deg and horizontal / vertical are detected, the area
     between parallel hatch lines is filled (closing radius CLOSE_PX), then
       "/" only -> class of the legend box that holds only "/" runs, "\\" only -> the box with only "\\" runs,
       both -> the box with both, horizontal+vertical grid -> the box with the square grid.
     Which direction belongs to which legend text is decided by measuring the legend boxes on the scan.
  bb_excav_2_4m: solid black areas (legend "2-4m").
  The legend items "4-6m" (empty outlined box) and ">6m" (illegible symbol) are not extracted.
Cell rule: majority of the cell's pixels (class "none" included); fractions are also written.

Outputs: checks/drawings_work/cells_bb17.csv, checks/drawings_bb17_registration.json,
         checks/drawings_bb17_gridline_fit.csv, checks/drawings_bb17_control_residuals.csv,
         checks/drawings_bb17_class_counts.csv, checks/drawings_bb17_overlay.png, checks/drawings_bb17_log.txt
Run: D:/anaconda3/python.exe -X utf8 -I scripts/27_bb17_fill_age.py
"""
import os, json, importlib.util
import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("drawings_lib", os.path.join(HERE, "drawings_lib.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
RL = L.RL
SEARCH, BAND, RUN_LINE, RUN_LINE_V = 25, 200, 11, 5
RUN, CLOSE_PX, OPEN_PX, MIN_GRID_PX = 25, 36, 10, 6900
log = []
g = L.grid()

scan = np.asarray(Image.open(os.path.join(L.WORK, "scan", "BB17.png")))
img = np.rot90(scan, k=-1)                    # 90 deg clockwise
assert img.shape == (2480, 3508)
bw = img < 128

# ---------------------------------------------------------------- registration from the printed grid lines
GL = pd.read_csv(os.path.join(L.INP, "drawings_bb17_gridlines.csv"))
vert = ndi.binary_opening(bw, structure=np.ones((RUN_LINE_V, 1), bool))   # vertical runs  (northing lines: short dashes)
horz = ndi.binary_opening(bw, structure=np.ones((1, RUN_LINE), bool))     # horizontal runs (easting lines)
fits = []
for _, r in GL.iterrows():
    pts = []
    if r.axis == "northing":                 # x = a + b*y
        for y0 in range(0, 2000, BAND):       # map area only (legend and title block lie below y = 1950)
            prof = vert[y0:y0 + BAND, r.seed_px_rotated - SEARCH:r.seed_px_rotated + SEARCH + 1].sum(0).astype(float)
            sm = ndi.uniform_filter1d(prof, 3)
            if sm.max() * 3 >= 0.06 * BAND:
                k = int(sm.argmax()); w = prof[max(k - 2, 0):k + 3]
                pts.append((y0 + BAND / 2, r.seed_px_rotated - SEARCH + max(k - 2, 0) + (w * np.arange(len(w))).sum() / w.sum() + 0.5))
    else:                                    # y = a + b*x
        for x0 in range(0, 3400, BAND):
            prof = horz[r.seed_px_rotated - SEARCH:r.seed_px_rotated + SEARCH + 1, x0:x0 + BAND].sum(1).astype(float)
            sm = ndi.uniform_filter1d(prof, 3)
            if sm.max() * 3 >= 0.12 * BAND:
                k = int(sm.argmax()); w = prof[max(k - 2, 0):k + 3]
                pts.append((x0 + BAND / 2, r.seed_px_rotated - SEARCH + max(k - 2, 0) + (w * np.arange(len(w))).sum() / w.sum() + 0.5))
    pts = np.array(pts)
    # straight line with most band positions within 2 px (all pairs of bands tried; deterministic), then least squares
    best = None
    for i in range(len(pts)):
        for j in range(i + 3, len(pts)):
            bb = (pts[j, 1] - pts[i, 1]) / (pts[j, 0] - pts[i, 0]); aa = pts[i, 1] - bb * pts[i, 0]
            if abs(bb) > 0.03:
                continue
            k = np.abs(pts[:, 1] - (aa + bb * pts[:, 0])) <= 2.0
            if best is None or k.sum() > best.sum():
                best = k
    keep = best
    b, a = np.polyfit(pts[keep, 0], pts[keep, 1], 1)
    fits.append(dict(line_id=r.line_id, axis=r.axis, value_m=r.value_m_as_printed, seed_px=r.seed_px_rotated, a=a, b=b,
                     n_bands=len(pts), n_used=int(keep.sum()), rms_px=float(np.sqrt(((pts[keep, 1] - (a + b * pts[keep, 0])) ** 2).mean())),
                     slope_deg=float(np.degrees(np.arctan(b)))))
F = pd.DataFrame(fits)
F.round(4).to_csv(os.path.join(L.CHK, "drawings_bb17_gridline_fit.csv"), index=False)
log.append(F.round(3).to_string(index=False))
assert (F.n_used >= 4).all(), "a grid line was not found on the scan"


def intersections(Fn, Fe):
    rows = []
    for _, n in Fn.iterrows():               # x = an + bn*y
        for _, e in Fe.iterrows():           # y = ae + be*x
            x = (n.a + n.b * e.a) / (1 - n.b * e.b); y = e.a + e.b * x
            rows.append((n.line_id, e.line_id, x, y, e.value_m, n.value_m))
    return pd.DataFrame(rows, columns=["n_line", "e_line", "x_px", "y_px", "easting", "northing"])


C = intersections(F[F.axis == "northing"], F[F.axis == "easting"])
P, res = RL.fit_affine(C[["x_px", "y_px"]].to_numpy(), C[["easting", "northing"]].to_numpy())
C["dE_m"], C["dN_m"] = res[:, 0], res[:, 1]; C["d_m"] = np.hypot(*res.T)
# 4-parameter comparison (image rows run downwards, so y is negated: fit_similarity has no reflection)
Ps, ress = RL.fit_similarity(np.c_[C.x_px, -C.y_px], C[["easting", "northing"]].to_numpy())
# leave one grid line out
loo = []
for lid in F.line_id:
    tr = C[(C.n_line != lid) & (C.e_line != lid)]; te = C[(C.n_line == lid) | (C.e_line == lid)]
    Pl, _ = RL.fit_affine(tr[["x_px", "y_px"]].to_numpy(), tr[["easting", "northing"]].to_numpy())
    dd = RL.apply_affine(Pl, te[["x_px", "y_px"]].to_numpy()) - te[["easting", "northing"]].to_numpy()
    for (_, t), q in zip(te.iterrows(), dd):
        loo.append(dict(left_out=lid, n_line=t.n_line, e_line=t.e_line, dE_m=q[0], dN_m=q[1], d_m=float(np.hypot(*q))))
LOO = pd.DataFrame(loo)
C["loo_max_d_m"] = [LOO[(LOO.n_line == a) & (LOO.e_line == b)].d_m.max() for a, b in zip(C.n_line, C.e_line)]
C.round(3).to_csv(os.path.join(L.CHK, "drawings_bb17_control_residuals.csv"), index=False)
sx, sy = np.hypot(*P[0]), np.hypot(*P[1])
regj = dict(source="PRA_012.pdf p17, 16152-10-BB-896 R03", image="scan rotated 90 deg clockwise, 3508 x 2480 px", matrix_affine=P.tolist(),
            n_control=len(C), rmse_m=RL.rmse(res), max_m=float(C.d_m.max()), pixel_size_m=[float(sx), float(sy)],
            similarity_rmse_m=RL.rmse(ress), leave_one_line_out_rmse_m=float(np.sqrt((LOO.d_m ** 2).mean())), leave_one_line_out_max_m=float(LOO.d_m.max()))
json.dump(regj, open(os.path.join(L.CHK, "drawings_bb17_registration.json"), "w"), indent=1)
log.append("control: 28 grid-line intersections; affine RMSE %.3f m, max %.3f m; pixel size %.4f x %.4f m; similarity (4-parameter) RMSE %.3f m"
           % (regj["rmse_m"], regj["max_m"], sx, sy, regj["similarity_rmse_m"]))
log.append("leave-one-grid-line-out: RMSE %.3f m, max %.3f m (n=%d predictions)" % (regj["leave_one_line_out_rmse_m"], regj["leave_one_line_out_max_m"], len(LOO)))

# ---------------------------------------------------------------- hatch classes
def close_r(m, r):
    dil = ndi.distance_transform_edt(~m) <= r
    return ndi.distance_transform_edt(dil) > r


def open_r(m, r):
    ero = ndi.distance_transform_edt(m) > r
    return ndi.distance_transform_edt(~ero) <= r


solid = ndi.binary_opening(bw, structure=np.ones((7, 7), bool))
thin = bw & ~ndi.binary_dilation(solid, structure=np.ones((7, 7), bool))
runs = {"/": ndi.binary_opening(thin, structure=np.eye(RUN, dtype=bool)[::-1]),
        "\\": ndi.binary_opening(thin, structure=np.eye(RUN, dtype=bool)),
        "-": ndi.binary_opening(thin, structure=np.ones((1, RUN), bool)),
        "|": ndi.binary_opening(thin, structure=np.ones((RUN, 1), bool))}
LB = pd.read_csv(os.path.join(L.INP, "drawings_bb17_legend_boxes.csv"))
sig = {}
for _, r in LB.iterrows():
    box = (slice(r.box_y0 + 6, r.box_y1 - 6), slice(r.box_x0 + 6, r.box_x1 - 6))        # inside the box frame
    n = {k: int(v[box].sum()) for k, v in runs.items()}
    n["solid"] = int(solid[box].sum())
    sig[r.legend_text_verbatim] = n
    log.append("legend box %-26s run pixels inside: %s" % (r.legend_text_verbatim, n))
hat = LB[LB.legend_group == "(hatch)"].legend_text_verbatim.tolist()
has = lambda t, k: sig[t][k] >= 20
only_a = [t for t in hat if has(t, "/") and not has(t, "\\")]
only_b = [t for t in hat if has(t, "\\") and not has(t, "/")]
both = [t for t in hat if has(t, "/") and has(t, "\\")]
grid_t = [t for t in hat if has(t, "-") and has(t, "|") and not has(t, "/") and not has(t, "\\")]
assert len(only_a) == len(only_b) == len(both) == len(grid_t) == 1, (only_a, only_b, both, grid_t)
log.append('hatch key measured on the legend: "/" only = %s ; "\\" only = %s ; both = %s ; square grid = %s' % (only_a[0], only_b[0], both[0], grid_t[0]))
assert sig["2-4m"]["solid"] > 1000

fa = close_r(runs["/"], CLOSE_PX); fb = close_r(runs["\\"], CLOSE_PX)
gridm = open_r(close_r(runs["-"], CLOSE_PX) & close_r(runs["|"], CLOSE_PX), OPEN_PX) & ~fa & ~fb
lab, n = ndi.label(gridm)
if n:
    sizes = ndi.sum(gridm, lab, range(1, n + 1))
    gridm = np.isin(lab, 1 + np.nonzero(sizes >= MIN_GRID_PX)[0])
NAMES = ["none", only_a[0], only_b[0], both[0], grid_t[0]]
cls = np.zeros(bw.shape, np.uint8)
cls[open_r(fa & ~fb, OPEN_PX)] = 1
cls[open_r(fb & ~fa, OPEN_PX)] = 2
cls[open_r(fa & fb, OPEN_PX)] = 3
cls[gridm] = 4

# ---------------------------------------------------------------- cells
H, W = bw.shape
xx, yy = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
E = xx * P[0, 0] + yy * P[1, 0] + P[2, 0]; N = xx * P[0, 1] + yy * P[1, 1] + P[2, 1]
idx = L.pixel_cell_index(E, N, g)
cnt = L.cell_counts(idx, cls, 5, len(g)); tot = cnt.sum(1); assert tot.min() > 0
age = np.array(NAMES)[cnt.argmax(1)]
cs = L.cell_counts(idx, solid.astype(np.uint8), 2, len(g))
sfrac = cs[:, 1] / cs.sum(1)
out = pd.DataFrame(dict(cell_id=g.cell_id, bb_fill_age=age, bb_fill_age_frac=np.round(cnt.max(1) / tot, 3),
                        bb_excav_2_4m=(sfrac >= 0.5).astype(int), bb_excav_2_4m_frac=np.round(sfrac, 3)))
out.to_csv(os.path.join(L.WORK, "cells_bb17.csv"), index=False)
cc = pd.DataFrame(dict(layer="bb_fill_age", **{"class": NAMES}, cells=[int((age == n_).sum()) for n_ in NAMES], pixels_in_grid=cnt.sum(0)))
cc = pd.concat([cc, pd.DataFrame(dict(layer="bb_excav_2_4m", **{"class": ["0", "1"]}, cells=[int((sfrac < 0.5).sum()), int((sfrac >= 0.5).sum())],
                                      pixels_in_grid=cs.sum(0)))], ignore_index=True)
cc.to_csv(os.path.join(L.CHK, "drawings_bb17_class_counts.csv"), index=False)
log.append("pixels per cell: median %d" % np.median(tot))
log.append(cc.to_string(index=False))

# ---------------------------------------------------------------- overlay
Pinv = RL.invert_affine(P)


def to_px(E_, N_):
    q = RL.apply_affine(Pinv, np.c_[np.asarray(E_, float), np.asarray(N_, float)])
    return q[:, 0], q[:, 1]


combo = pd.Series(np.where(out.bb_excav_2_4m == 1, "2-4m (solid black)", age))
L.overlay(img, to_px, g, combo, os.path.join(L.CHK, "drawings_bb17_overlay.png"), "BB 16152-10-BB-896: cell class outlines",
          holes=L.holes(), boundary=L.boundary_bng(), scale=0.75,
          extra_points=[("grid-line intersections used as control", C.easting, C.northing, dict(marker="o", ls="", mfc="none", mec="magenta", ms=9, mew=1.2))])
open(os.path.join(L.CHK, "drawings_bb17_log.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
print("\n".join(log))
