"""Route D.  Arup file note 268591-17 (255788_AdditionalGI_Buildings.pdf) Drawing 1, p6: the completed Phase 1 locations
are vector paths and the 17 proposed locations are marker glyphs.  Georeference the page with the 17 proposed
coordinates of Table 1 (matched as a point set, NOT by ID) and transform the Phase 1 symbol centres to BNG.
Outputs: checks/routeD_control_residuals.csv, checks/routeD_fit_summary.json, work/routeD_symbols.csv
Run:  D:/anaconda3/python.exe scripts/07_routeD_vector_symbols.py
"""
import os, json, csv
import numpy as np
import pandas as pd
import rasterlib as RL

ROOT = RL.ROOT
d = json.load(open(os.path.join(ROOT, "work", "vector", "AGI_p6.json"), encoding="utf-8"))
gb = json.load(open(os.path.join(ROOT, "work", "tables", "marker_glyph_boxes.json")))
cen_em = gb["255788_AdditionalGI_Buildings.pdf p6 /ESRIDefaultMarker char 33"]["centre_em"]
FRAME_XMAX = 615.0          # right edge of the map frame on this sheet (legend is to the right); see checks/00
SCALE_NOMINAL = 2000 * 0.0254 / 72     # m per point at the stated 1:2,000

# --- proposed-location markers: the big '!' glyph of each three-glyph marker
mk = [(t["x"] + t["m"][0] * cen_em[0], t["y"] + t["m"][3] * cen_em[1]) for t in d["texts"]
      if t["font"] == "/ESRIDefaultMarker" and t["s"] == "!" and abs(t["m"][0] - 39.59) < 0.05 and t["x"] < FRAME_XMAX]
mk = np.array(sorted(set((round(x, 3), round(y, 3)) for x, y in mk)))
labels = [(t["s"], t["x"], t["y"]) for t in d["texts"] if t["font"] == "/ArialMT" and t["s"].startswith("BH0") and len(t["s"]) == 5]
tab = pd.read_csv(os.path.join(ROOT, "work", "tables", "agi_table1_proposed.csv"))
T = tab[["easting", "northing"]].to_numpy(float)
print("markers on map:", len(mk), " table rows:", len(T), " drawing labels:", len(labels))

# --- match by geometry: vote for the translation with the scale fixed at 1:2,000 and north up
votes = (T[None, :, :] - SCALE_NOMINAL * mk[:, None, :]).reshape(-1, 2)
best, bestn = None, -1
for v in votes:
    n = (np.hypot(*(votes - v).T) < 3.0).sum()
    if n > bestn:
        best, bestn = v, n
t0 = votes[np.hypot(*(votes - best).T) < 3.0].mean(0)
pred = SCALE_NOMINAL * mk + t0
dist = np.hypot(pred[:, None, 0] - T[None, :, 0], pred[:, None, 1] - T[None, :, 1])
assign = dist.argmin(1)
assert len(set(assign)) == len(mk) == len(T), "matching is not one-to-one"
print("translation votes within 3 m of the mode:", bestn, " max match distance (m):", round(float(dist.min(1).max()), 3))
second = np.sort(dist, 1)[:, 1].min()
print("smallest distance to any second-best table row (m):", round(float(second), 1))
Tm = T[assign]
# a marker whose Table 1 partner is more than 3 m from the voted position is not used as control (reported below)
inl = dist.min(1) < 3.0
print("control points used:", int(inl.sum()), " excluded:", int((~inl).sum()))
mk_all, Tm_all = mk, Tm
mk, Tm = mk[inl], Tm[inl]

fits = {}
P1, r1 = RL.fit_translation(mk, Tm, SCALE_NOMINAL); fits["translation_fixed_scale_1to2000"] = (P1, r1, 2)
P2, r2 = RL.fit_similarity(mk, Tm, allow_rotation=False); fits["scale_translation"] = (P2, r2, 3)
P3, r3 = RL.fit_similarity(mk, Tm, allow_rotation=True); fits["similarity"] = (P3, r3, 4)
P4, r4 = RL.fit_affine(mk, Tm); fits["affine"] = (P4, r4, 6)
summary = {}
for k, (P, r, npar) in fits.items():
    e = np.hypot(r[:, 0], r[:, 1])
    summary[k] = dict(n_params=npar, rmse_m=RL.rmse(r), max_m=float(e.max()), matrix=P.tolist(),
                      scale_m_per_pt=float(np.hypot(P[0, 0], P[0, 1])), rotation_deg=float(np.degrees(np.arctan2(P[0, 1], P[0, 0]))))
    print(f"{k:34s} rmse {RL.rmse(r):.3f} m  max {e.max():.3f} m  scale {summary[k]['scale_m_per_pt']:.6f}  rot {summary[k]['rotation_deg']:.4f} deg")
summary["scale_nominal_m_per_pt"] = SCALE_NOMINAL
summary["chosen"] = "similarity"
summary["n_control_used"] = int(inl.sum()); summary["n_control_excluded"] = int((~inl).sum())
summary["note"] = ("Table 1 coordinates are printed to 0.1 m or 1 m; glyph centre from the embedded font glyph box. "
                   "Residuals measure only the consistency page<->Table 1, not survey accuracy.")
P = P3
json.dump(summary, open(os.path.join(ROOT, "checks", "routeD_fit_summary.json"), "w"), indent=1)

# nearest drawing label to each marker (information only; these label IDs differ from the Table 1 row IDs)
rows = []
fitted = RL.apply_affine(P, mk_all)
for i, (m, a) in enumerate(zip(mk_all, assign)):
    lab = min(labels, key=lambda L: np.hypot(L[1] - m[0], L[2] - m[1]))
    dE, dN = fitted[i] - Tm_all[i]
    rows.append(dict(marker_x_pt=m[0], marker_y_pt=m[1], nearest_drawing_label=lab[0], matched_table_row_id=tab.table_row_id[a],
                     table_E=Tm_all[i, 0], table_N=Tm_all[i, 1], fit_E=fitted[i, 0], fit_N=fitted[i, 1],
                     dE_m=dE, dN_m=dN, d_m=float(np.hypot(dE, dN)), used_as_control=bool(inl[i])))
pd.DataFrame(rows).round(3).to_csv(os.path.join(ROOT, "checks", "routeD_control_residuals.csv"), index=False)

# --- Phase 1 symbols (vector paths)
COL = {(0.8196, 1.0, 0.451): "BH_40m_Chalk", (0.0, 0.3608, 0.902): "BH_30m_ThanetSand", (0.5216, 0.302, 0.0): "BH_20m_LambethGroup",
       (1.0, 0.6667, 0.0): "BH_15m_RiverTerraceDeposits", (0.149, 0.451, 0.0): "BH_Alluvium", (0.6588, 0.0, 0.0): "BH_MadeGround"}
sym = []
purple = []
for p in d["paths"]:
    b = p["bbox"]; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    w, h = b[2] - b[0], b[3] - b[1]
    f = tuple(p["fill"] or ())
    if p["op"] != "f" or cx > FRAME_XMAX:
        continue
    if f in COL and p["n_pts"] == 55 and abs(w - 20) < 0.1 and abs(h - 20) < 0.1:
        sym.append(dict(kind="borehole", legend_class=COL[f], x_pt=cx, y_pt=cy))
    elif f == (0.0, 0.0, 0.0) and p["n_pts"] == 31 and abs(w - 20) < 0.1 and abs(h - 20) < 0.1:
        sym.append(dict(kind="trial_pit", legend_class="Trial pit", x_pt=cx, y_pt=cy))
    elif f == (0.5177, 0.0, 0.6588):
        purple.append(b)
# trench symbol = 4 purple parts drawn consecutively; group parts whose boxes lie within 15 pt
groups = []
for b in purple:
    c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    for g in groups:
        if abs(g["c"][0] - c[0]) < 15 and abs(g["c"][1] - c[1]) < 15:
            g["b"].append(b); break
    else:
        groups.append(dict(c=c, b=[b]))
for g in groups:
    bb = np.array(g["b"])
    sym.append(dict(kind="trial_trench", legend_class="Trial trench", n_parts=len(bb),
                    x_pt=(bb[:, 0].min() + bb[:, 2].max()) / 2, y_pt=(bb[:, 1].min() + bb[:, 3].max()) / 2))
S = pd.DataFrame(sym)
EN = RL.apply_affine(P, S[["x_pt", "y_pt"]].to_numpy())
S["easting"], S["northing"] = EN[:, 0], EN[:, 1]
S = S.sort_values(["northing"], ascending=False).reset_index(drop=True)
S.insert(0, "sym_id", ["V%03d" % (i + 1) for i in range(len(S))])
S.round(3).to_csv(os.path.join(ROOT, "work", "routeD_symbols.csv"), index=False)
print(S.kind.value_counts().to_dict(), S.legend_class.value_counts().to_dict())
print("E range", round(S.easting.min(), 1), round(S.easting.max(), 1), "N range", round(S.northing.min(), 1), round(S.northing.max(), 1))
