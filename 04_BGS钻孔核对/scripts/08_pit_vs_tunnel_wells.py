"""Check the LIDAR pit (cells below -2 mOD) against the alignments of the two cooling water tunnels.

The tunnel alignments are taken from the 2023 well positions along each tunnel
(Ecologia Phase 1 well installation report, borehole log headers, in
01_资料/规划申请/24-00965-AOD_规划条件9de验收/验收报告附录_300489-300517). A straight line is fitted to each
group of wells and extended towards the pit.

Input : 01_资料/公开数据/ea_lidar_composite_dtm_1m_site_bbox_wcs.tif
Output: checks/lidar_pit_tunnel_alignment.txt
Run   : D:/anaconda3/python.exe -X utf8 -I scripts/08_pit_vs_tunnel_wells.py
"""
import os
import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
TIF = os.path.join(BASE, "01_资料/公开数据", "ea_lidar_composite_dtm_1m_site_bbox_wcs.tif")

with tifffile.TiffFile(TIF) as t:
    pg = t.pages[0]; a = pg.asarray().astype("float64"); mt = pg.tags[34264].value
x0, y0, dx, dy = mt[3], mt[7], mt[0], mt[5]
rr, cc = np.where((a > -1e30) & (a < -2))
E = x0 + (cc + 0.5) * dx; N = y0 + (rr + 0.5) * dy
cE, cN = E.mean(), N.mean()
lines = ["cells below -2 mOD: %d ; E %.1f-%.1f, N %.1f-%.1f ; min %.3f mOD ; centre E %.1f N %.1f"
         % (len(rr), E.min(), E.max(), N.min(), N.max(), a[rr, cc].min(), cE, cN)]

WELLS = {"tunnel A (2 wells)": [(549083.06, 182128.90), (549092.20, 182150.19)],
         "tunnel B (6 wells)": [(548945.33, 182072.04), (548950.67, 182076.90), (548956.35, 182082.15),
                                (548979.74, 182104.66), (549017.60, 182144.54), (549046.65, 182178.47)]}
for name, w in WELLS.items():
    P = np.array(w); c = P.mean(axis=0); u = np.linalg.svd(P - c)[2][0]
    if u[1] < 0: u = -u
    v = np.array([cE, cN]) - c
    lines.append("%s: bearing %.1f deg from grid north; pit centre is %.0f m beyond the well centroid along the line, %.1f m off the line"
                 % (name, np.degrees(np.arctan2(u[0], u[1])), v @ u, abs(v @ np.array([-u[1], u[0]]))))
out = os.path.join(ROOT, "checks", "lidar_pit_tunnel_alignment.txt")
open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
