"""02  Read Figure 2 of Arup (2021) into one yes-no value per Phase 1 hole: black, ashy Made Ground encountered.

The figure shows every ground investigation location as a dot: red where black, ashy Made Ground was met ("within the
top 0.8m", Arup 2021 Seg001 PDF p.27), grey elsewhere (legend: checks/black_ash_work/figure2_legend.ppm).
Steps: (1) dots are found by colour, after removing lines thinner than 3 pixels; (2) the picture is placed on the
National Grid by fitting it to the hole positions of folder 03 (start: bounding boxes; then nearest-pair least squares,
6-parameter fit, repeated until the pairs stop changing); (3) every hole takes the colour of the dot nearest to it.
Holes farther than MAX_M from a dot get no value. Where a red and a grey dot lie within 3.5 m of one hole position (two
holes drawn at one place, one of each colour), both holes take the value of the position: met. The value is Arup's own reading of the logs; the Phase 1 logs are
not in the public files, so it cannot be checked against them here.

Input : checks/black_ash_work/figure2_map.ppm (script 41), folder 03 holes_master.csv
Output: data/black_ash_holes.csv, checks/black_ash_registration.txt, checks/black_ash_dots.csv
No random numbers. Run: D:/anaconda3/python.exe -X utf8 -I scripts/02_black_ash_points.py
"""
import os
import sys
import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, CHECKS, D_HOLES, Log

MAX_M = 6.0
say = Log("black_ash_registration.txt")
a = np.asarray(Image.open(os.path.join(CHECKS, "black_ash_work", "figure2_map.ppm"))).astype(int)
R, G, B = a[..., 0], a[..., 1], a[..., 2]
MASK = {"red": (R > 180) & (G < 80) & (B < 80), "grey": (abs(R - G) < 12) & (abs(G - B) < 12) & (R > 90) & (R < 170)}
dots = []
for colour, m in MASK.items():
    o = ndi.binary_opening(m, structure=np.ones((3, 3)))
    lab, n = ndi.label(o)
    size = ndi.sum(o, lab, range(1, n + 1))
    typical = np.median(size)
    for k, (cy, cx) in enumerate(ndi.center_of_mass(o, lab, range(1, n + 1))):
        if size[k] >= 0.6 * typical:
            dots.append(dict(colour=colour, px_x=round(cx, 2), px_y=round(cy, 2), pixels=int(size[k])))
        else:
            say("dropped a %s patch of %d pixels at x %.0f, y %.0f (smaller than a dot)" % (colour, size[k], cx, cy))
# A grey dot drawn under a red one shows only its left rim and is not found above. Every dot is drawn at whole pixels, so
# the rim of a grey dot carries the same two pixel colours one above the other (6e565d over 6e5670). The offset from that
# pair to the centre is measured on the grey dots found above; a pair with no grey dot at that offset is a hidden grey dot.
def colour_is(c):
    return (R == c[0]) & (G == c[1]) & (B == c[2])


ys, xs = np.nonzero(colour_is((0x6e, 0x56, 0x5d))[:-1] & colour_is((0x6e, 0x56, 0x70))[1:])
gx = np.array([d["px_x"] for d in dots if d["colour"] == "grey"])
gy = np.array([d["px_y"] for d in dots if d["colour"] == "grey"])
near = [int(np.hypot(gx - x, gy - y).argmin()) for x, y in zip(xs, ys)]
dist = np.array([np.hypot(gx[k] - x, gy[k] - y) for k, x, y in zip(near, xs, ys)])
known = dist < 5
ox, oy = np.median(gx[np.array(near)[known]] - xs[known]), np.median(gy[np.array(near)[known]] - ys[known])
say("rim pixel pairs of grey dots: %d, of which %d belong to a grey dot found above (offset to the centre %.1f, %.1f pixels)"
    % (len(xs), int(known.sum()), ox, oy))
for x, y in zip(xs[~known], ys[~known]):
    dots.append(dict(colour="grey", px_x=round(x + ox, 2), px_y=round(y + oy, 2), pixels=0, partly_hidden=1))
    say("grey dot hidden under a red dot, placed from its rim: x %.1f, y %.1f" % (x + ox, y + oy))
D = pd.DataFrame(dots)
D["partly_hidden"] = D.get("partly_hidden", pd.Series(0, index=D.index)).fillna(0).astype(int)
say("dots found: red %d, grey %d" % ((D.colour == "red").sum(), (D.colour == "grey").sum()))

H = pd.read_csv(os.path.join(D_HOLES, "holes_master.csv")).query("phase == 'P1'")[["hole_id", "easting", "northing"]].reset_index(drop=True)
P = np.c_[D.px_x, D.px_y]
Q = np.c_[H.easting, H.northing]
s = ((Q[:, 0].max() - Q[:, 0].min()) / (P[:, 0].max() - P[:, 0].min()) + (Q[:, 1].max() - Q[:, 1].min()) / (P[:, 1].max() - P[:, 1].min())) / 2
M = np.array([[s, 0, Q[:, 0].min() - s * P[:, 0].min()], [0, -s, Q[:, 1].max() + s * P[:, 1].min()]])
say("start: %.3f m per pixel (north up, from the bounding boxes)" % s)
A = np.c_[P, np.ones(len(P))]
prev = None
for it in range(30):
    T = A @ M.T
    d = np.hypot(T[:, None, 0] - Q[None, :, 0], T[:, None, 1] - Q[None, :, 1])
    j = d.argmin(1)                                   # nearest hole of every dot
    keep = d[np.arange(len(P)), j] < (25 if it < 3 else 8)
    pairs = tuple(j[keep])
    M = np.linalg.lstsq(A[keep], Q[j[keep]], rcond=None)[0].T
    if pairs == prev:
        break
    prev = pairs
T = A @ M.T
d = np.hypot(T[:, None, 0] - Q[None, :, 0], T[:, None, 1] - Q[None, :, 1])
res = d[np.arange(len(P)), d.argmin(1)]
say("fit after %d rounds: %d of %d dots paired; residual of the paired dots: RMSE %.2f m, median %.2f m, maximum %.2f m"
    % (it + 1, int(keep.sum()), len(P), float(np.sqrt((res[keep] ** 2).mean())), float(np.median(res[keep])), float(res[keep].max())))
say("pixel size after the fit: %.3f m (x), %.3f m (y)" % (np.hypot(M[0, 0], M[1, 0]), np.hypot(M[0, 1], M[1, 1])))
D["easting"], D["northing"] = T[:, 0].round(2), T[:, 1].round(2)
D["nearest_hole"], D["nearest_hole_m"] = H.hole_id.to_numpy()[d.argmin(1)], res.round(2)
D.to_csv(os.path.join(CHECKS, "black_ash_dots.csv"), index=False)

k = d.argmin(0)                                       # nearest dot of every hole
H["dot_m"] = d[k, np.arange(len(H))].round(2)
H["black_ashy_mg"] = np.where(H.dot_m <= MAX_M, np.where(D.colour.to_numpy()[k] == "red", 1.0, 0.0), np.nan)
both = np.array([len(set(D.colour[d[:, i] <= 3.5])) > 1 for i in range(len(H))])
H.loc[both, "black_ashy_mg"] = 1.0
H["red_and_grey_dot_at_position"] = both.astype(int)
H["dot_shared_with"] = [";".join(H.hole_id[(k == k[i]) & (H.index != i) & (H.dot_m <= MAX_M)]) for i in range(len(H))]
H["source"] = "Arup 2021 Figure 2 (Seg001 PDF p.28), dot colour"
H.to_csv(os.path.join(DATA, "black_ash_holes.csv"), index=False)
say("holes: %d; with a dot within %.0f m: %d (yes %d, no %d); without: %s" % (len(H), MAX_M, int(H.black_ashy_mg.notna().sum()), int((H.black_ashy_mg == 1).sum()),
    int((H.black_ashy_mg == 0).sum()), ", ".join(H.hole_id[H.black_ashy_mg.isna()]) or "none"))
say("holes with a red and a grey dot within 3.5 m (two holes at one plotted position, one of each colour; which hole is which cannot be told, "
    "the value is given by position: met): %s" % (", ".join(H.hole_id[both]) or "none"))
say("dots with no hole within %.0f m: %d" % (MAX_M, int((res > MAX_M).sum())))
say("holes at one plotted position (one dot for two holes, or the two dots of the line above): %s" % ("; ".join(sorted({"+".join(sorted([h] + s.split(";"))) for h, s in zip(H.hole_id, H.dot_shared_with) if s})) or "none"))
