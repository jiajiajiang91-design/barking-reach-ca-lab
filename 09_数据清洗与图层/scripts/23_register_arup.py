"""23  Register the Arup 2019 PRA drawings (PRA_002 pp1-4 = Drawings 3-6, PRA_003 pp1-4 = Drawings 7-10) to BNG.

The drawings carry no grid ticks.  Control = the red "Site boundary" polyline (42 vertices, a vector path on every
drawing).  The same 42-vertex polyline is on Arup file note 268591-17 Drawing 1 (255788_AdditionalGI_Buildings.pdf p6),
which 03_孔位定位核实 registered to BNG from 16 tabulated borehole coordinates (similarity, RMSE 0.107 m).
  1. boundary vertices of that drawing -> BNG with the stored matrix (03_孔位定位核实/checks/routeD_fit_summary.json);
  2. similarity fit page points -> BNG for the 1:3,000 frame (Drawings 3,4,5,7,8,9,10 share it) and the 1:4,250 frame
     (Drawing 6), residuals per vertex;
  3. check on points NOT used in the fit: historical hole symbols of Drawing 3 against the coordinates printed on the
     BGS logs (04_BGS钻孔核对/data/bgs_holes.csv, precision "± METRE" rows only), matched by hole name;
  4. check: share of the 6,843 grid cell centres that fall inside the registered boundary.

Outputs: checks/drawings_registration_arup.json, checks/drawings_registration_arup_boundary_residuals.csv,
         checks/drawings_registration_arup_d03_holes.csv, checks/drawings_site_boundary_bng.csv,
         checks/drawings_registration_arup_log.txt
Run: D:/anaconda3/python.exe -X utf8 -I scripts/23_register_arup.py
"""
import os, json, importlib.util
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("drawings_lib", os.path.join(HERE, "drawings_lib.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
RL = L.RL

LOG = open(os.path.join(L.CHK, "drawings_registration_arup_log.txt"), "w", encoding="utf-8")


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s); LOG.write(s + "\n")


def red_boundary(d):
    c = [p for p in d["paths"] if p["op"] == "S" and p["stroke"] and len(p["stroke"]) == 3 and p["stroke"][0] > 0.9
         and p["stroke"][1] < 0.1 and p["stroke"][2] < 0.1 and p["n_pts"] == 42]
    assert len(c) == 1, len(c)
    return np.array(c[0]["sub"][0], float)


# ---- 1. reference boundary in BNG
ref = json.load(open(os.path.join(L.D_HOLES, "work", "vector", "AGI_p6.json"), encoding="utf-8"))
fit_holes = json.load(open(os.path.join(L.D_HOLES, "checks", "routeD_fit_summary.json")))
P_HOLES = np.array(fit_holes[fit_holes["chosen"]]["matrix"])
B_ref_pt = red_boundary(ref)
B_bng = RL.apply_affine(P_HOLES, B_ref_pt)
say("reference: 255788_AdditionalGI_Buildings.pdf p6, boundary vertices", len(B_bng), "; 18 Route D fit '%s' RMSE %.3f m on %d control points"
    % (fit_holes["chosen"], fit_holes[fit_holes["chosen"]]["rmse_m"], fit_holes["n_control_used"]))
pd.DataFrame(B_bng, columns=["easting", "northing"]).round(3).rename_axis("vertex").to_csv(
    os.path.join(L.CHK, "drawings_site_boundary_bng.csv"))
x, y = B_bng[:, 0], B_bng[:, 1]
say("boundary polygon area: %.2f ha (Arup states 17.9 ha)" % (abs(L.ring_area(B_bng)) / 1e4))

# ---- 2. fits
tags = ["D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10"]
bnd = {t: red_boundary(L.load_vector(t)) for t in tags}
frameA = [t for t in tags if t != "D06"]
for t in frameA:
    assert np.abs(bnd[t] - bnd["D04"]).max() < 2e-3, t
say("boundary page coordinates identical (<0.002 pt) on", ", ".join(frameA), "-> one map frame")
out = {}
rows = []
for name, t, denom in (("frame_1to3000", "D04", 3000), ("frame_1to4250", "D06", 4250)):
    src = bnd[t]
    # vertex order: same polyline, same order (checked by the residuals below)
    P, res = RL.fit_similarity(src, B_bng)
    e = np.hypot(*res.T)
    Pa, resa = RL.fit_affine(src, B_bng)
    out[name] = dict(drawings=frameA if t == "D04" else ["D06"], n_vertices=len(src), matrix=P.tolist(),
                     rmse_m=RL.rmse(res), max_m=float(e.max()), scale_m_per_pt=float(np.hypot(*P[0])),
                     scale_nominal_m_per_pt=denom * 0.0254 / 72, rotation_deg=float(np.degrees(np.arctan2(P[0, 1], P[0, 0]))),
                     affine_rmse_m=RL.rmse(resa))
    say("%s (%s): similarity RMSE %.4f m, max %.4f m, scale %.6f m/pt (nominal %.6f), rotation %.4f deg; affine RMSE %.4f m"
        % (name, t, RL.rmse(res), e.max(), out[name]["scale_m_per_pt"], out[name]["scale_nominal_m_per_pt"],
           out[name]["rotation_deg"], RL.rmse(resa)))
    for i in range(len(src)):
        rows.append(dict(frame=name, vertex=i, x_pt=src[i, 0], y_pt=src[i, 1], E_ref=B_bng[i, 0], N_ref=B_bng[i, 1],
                         dE_m=res[i, 0], dN_m=res[i, 1], d_m=e[i]))
pd.DataFrame(rows).round(4).to_csv(os.path.join(L.CHK, "drawings_registration_arup_boundary_residuals.csv"), index=False)
say("note: these residuals only show that the boundary polyline has the same shape on both drawings; the absolute"
    " accuracy is inherited from the 18 Route D registration (RMSE 0.107 m) plus the checks below.")
PA = np.array(out["frame_1to3000"]["matrix"])

# ---- 3. Drawing 3 hole symbols against BGS log coordinates (not used in the fit)
gb = json.load(open(os.path.join(L.WORK, "marker_glyph_boxes.json")))
d3 = L.load_vector("D03")
cen = {33: gb["D03 PRA_002.pdf p1 /ESRIDefaultMarker char 33"]["centre_em"], 34: gb["D03 PRA_002.pdf p1 /ESRIDefaultMarker char 34"]["centre_em"]}
FRAME_XMAX = 963.697
mk = [(t["x"] + t["m"][0] * cen[ord(t["s"])][0], t["y"] + t["m"][3] * cen[ord(t["s"])][1], t["s"]) for t in d3["texts"]
      if t["font"] == "/ESRIDefaultMarker" and t["s"] in ('!', '"') and abs(t["m"][0] - 9.72) < 0.01 and t["x"] < FRAME_XMAX - 20]
lab = [(t["s"], t["x"], t["y"]) for t in d3["texts"] if t["font"] == "/Arial-BoldMT" and abs(t["m"][0] - 5.94) < 0.01 and t["x"] < FRAME_XMAX - 20]
say("\nDrawing 3: marker symbols in the map frame:", len(mk), "; hole labels:", len(lab))
# each label sits at a fixed offset from its marker centre (ArcMap label placement "top right"); the offset is taken
# as the most frequent nearest-marker offset, then every label is paired with the marker closest to label - offset
M = np.array([[m[0], m[1]] for m in mk]); Lb = np.array([[l[1], l[2]] for l in lab])
d0 = Lb[:, None, :] - M[None, :, :]
near = np.hypot(d0[..., 0], d0[..., 1]).argmin(1)
off0 = np.median(Lb - M[near], 0)
dist = np.hypot(*(Lb[:, None, :] - off0 - M[None, :, :]).transpose(2, 0, 1))
pair = dist.argmin(1)
dmin = dist.min(1)
say("label - marker centre offset (pt): median", np.round(off0, 3), "; labels within 0.5 pt of that offset: %d of %d; max %.2f pt"
    % ((dmin < 0.5).sum(), len(lab), dmin.max()))
say("labels displaced from the standard offset (paired with the nearest marker, flagged):",
    [(lab[i][0], round(float(dmin[i]), 1)) for i in np.nonzero(dmin >= 0.5)[0]])
std = dmin < 0.5
assert len(set(pair[std])) == std.sum(), "standard-offset pairing is not one-to-one"
# displaced labels: one-to-one assignment among the markers that are left (minimum total distance); flagged, and
# NOT used in the statistics below
from scipy.optimize import linear_sum_assignment
left_m = np.array(sorted(set(range(len(mk))) - set(pair[std])))
left_l = np.nonzero(~std)[0]
ri, ci = linear_sum_assignment(dist[np.ix_(left_l, left_m)])
pair[left_l[ri]] = left_m[ci]
dmin[left_l[ri]] = dist[left_l[ri], left_m[ci]]
sym = pd.DataFrame(dict(label=[l[0] for l in lab], glyph=[mk[j][2] for j in pair], x_pt=M[pair, 0], y_pt=M[pair, 1],
                        label_offset_dev_pt=np.round(dmin, 2), label_standard_offset=std))
EN = RL.apply_affine(PA, sym[["x_pt", "y_pt"]].to_numpy())
sym["easting"], sym["northing"] = EN[:, 0], EN[:, 1]
bgs = pd.read_csv(os.path.join(L.D_BGS, "data", "bgs_holes.csv"))
bgs = bgs[bgs.precision.astype(str).str.strip() == "± METRE"].copy()
bgs["key"] = bgs.canonical_id.astype(str).str.replace("TP ", "", regex=False).str.strip()
rows = []
for _, s in sym.iterrows():
    for key in s.label.split("/"):
        b = bgs[bgs.key == key]
        if len(b) == 1:
            b = b.iloc[0]
            rows.append(dict(label=s.label, label_standard_offset=bool(s.label_standard_offset), bgs_key=key, bgs_reference=b.reference,
                             E_drawing=s.easting, N_drawing=s.northing,
                             E_bgs=b.easting, N_bgs=b.northing, dE_m=s.easting - b.easting, dN_m=s.northing - b.northing))
H = pd.DataFrame(rows)
H["d_m"] = np.hypot(H.dE_m, H.dN_m)
H.round(2).to_csv(os.path.join(L.CHK, "drawings_registration_arup_d03_holes.csv"), index=False)
say("holes matched by name to BGS '± METRE' rows:", len(H), "of", len(sym), "symbols; with a displaced label (left out of the statistics):", int((~H.label_standard_offset).sum()))
H = H[H.label_standard_offset].reset_index(drop=True)
say("  dE mean %.2f m, dN mean %.2f m; RMSE %.2f m; median %.2f m; p90 %.2f m; max %.2f m (%s)"
    % (H.dE_m.mean(), H.dN_m.mean(), np.sqrt((H.d_m ** 2).mean()), H.d_m.median(), H.d_m.quantile(0.9), H.d_m.max(), H.loc[H.d_m.idxmax(), "label"]))
big = H[H.d_m > 5]
say("  holes off by more than 5 m:", len(big), big[["label", "dE_m", "dN_m", "d_m"]].round(1).to_dict("records"))
ok = H[H.d_m <= 5]
say("  without those: n %d, dE mean %.2f, dN mean %.2f, RMSE %.2f m" % (len(ok), ok.dE_m.mean(), ok.dN_m.mean(), np.sqrt((ok.d_m ** 2).mean())))
out["check_d03_holes_vs_bgs"] = dict(n=len(H), rmse_m=float(np.sqrt((H.d_m ** 2).mean())), median_m=float(H.d_m.median()),
                                     max_m=float(H.d_m.max()), mean_dE_m=float(H.dE_m.mean()), mean_dN_m=float(H.dN_m.mean()),
                                     n_over_5m=int(len(big)), rmse_m_without_over_5m=float(np.sqrt((ok.d_m ** 2).mean())),
                                     note="BGS coordinates are printed to 1 m; Arup's symbol positions are Arup's own plotting of the historical holes")

# ---- 4. grid cells inside the boundary
g = L.grid()
ins = L.poly_mask_points([B_bng.tolist()], g.easting.to_numpy(), g.northing.to_numpy())
say("\ngrid cell centres inside the registered boundary: %d of %d (%.1f %%)" % (ins.sum(), len(g), 100 * ins.mean()))
out["check_grid_cells_inside_boundary"] = dict(n_inside=int(ins.sum()), n_cells=int(len(g)))
out["reference"] = dict(source="01_资料/规划申请/21-00903-AOD_规划条件9a附件/255788_AdditionalGI_Buildings.pdf p6 Drawing 1, registered in folder 03 (routeD_fit_summary.json)",
                        rmse_m_of_reference_fit=fit_holes[fit_holes["chosen"]]["rmse_m"])
json.dump(out, open(os.path.join(L.CHK, "drawings_registration_arup.json"), "w"), indent=1)
LOG.close()
