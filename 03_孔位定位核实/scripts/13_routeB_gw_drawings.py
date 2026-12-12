"""Route B.  Groundwater concentration drawings 10-49 (Seg002 pp1-17, Seg003 pp1-16, Seg004 pp1-7).
Per sheet:
  1. register the page to the file-note Drawing 1 frame with the 42-vertex site boundary polyline (vector on both),
     then to BNG with the Route D similarity;
  2. read the value labels "BHxxx Rn: ..." from the text layer (ID + anchor position);
  3. detect the borehole symbols in the sheet raster and match them to Route D symbols.
Checks produced:
  - label anchor vs hole position (how wrong a label-anchor-as-coordinate would be),
  - per sheet: set of label IDs (text layer) == set of IDs transcribed from Drawing 4 for the symbols found on the sheet
    (this tests the visual transcription for the monitored boreholes without any reading by eye),
  - raster symbol vs Route D position per sheet (registration check),
  - symbols present in the raster with no Route D counterpart (BH036A).
Outputs: checks/routeB_sheet_registration.csv, checks/routeB_labels.csv, checks/routeB_label_offset_summary.json,
         checks/routeB_id_confirmation.csv, checks/routeB_id_set_check.csv, checks/routeB_symbols_vs_routeD.csv,
         checks/routeB_unmatched_symbols.csv
Run:  D:/anaconda3/python.exe -X utf8 scripts/13_routeB_gw_drawings.py
"""
import os, re, json, glob
import numpy as np
import pandas as pd
import rasterlib as RL

ROOT = RL.ROOT
VEC = os.path.join(ROOT, "work", "vector")
PD_ = np.array(json.load(open(os.path.join(ROOT, "checks", "routeD_fit_summary.json")))["similarity"]["matrix"])
V = pd.read_csv(os.path.join(ROOT, "work", "routeD_symbols.csv")).merge(
    pd.read_csv(os.path.join(ROOT, "data_input", "label_transcription_drawing4.csv")), on="sym_id")
VB = V[V.kind == "borehole"].reset_index(drop=True)

def boundary(d):
    c = [p for p in d["paths"] if p["op"] == "S" and tuple(p["stroke"] or ()) == (1.0, 0.0, 0.0) and p["n_pts"] == 42]
    assert len(c) == 1
    return np.array(c[0]["sub"][0])

B_ref = boundary(json.load(open(os.path.join(VEC, "AGI_p6.json"), encoding="utf-8")))
STRATA = {"Made Ground": "BH_MadeGround", "Alluvium": "BH_Alluvium", "RTD": "BH_15m_RiverTerraceDeposits",
          "Thanet Formation": "BH_30m_ThanetSand", "Chalk": "BH_40m_Chalk"}

reg, labs, symrows, unm, setchk = [], [], [], [], []
for f in sorted(glob.glob(os.path.join(VEC, "GW_*.json"))):
    d = json.load(open(f, encoding="utf-8")); tag = d["tag"]
    dwg = [t["s"].strip() for t in d["texts"] if t["font"] == "/Arial-BoldMT" and abs(t["y"] - 61.31) < 0.6 and t["x"] > 620]
    ttl = [t for t in d["texts"] if t["font"] == "/Arial-BoldMT" and abs(t["m"][0] - 8.82) < 0.01 and 150 < t["y"] < 215 and t["x"] > 620]
    title = " / ".join(t["s"].strip() for t in sorted(ttl, key=lambda t: -t["y"]))
    B = boundary(d)
    Pt, rt = RL.fit_translation(B, B_ref, 1.0)
    Ps, rs = RL.fit_similarity(B, B_ref, allow_rotation=True)
    to_bng = lambda xy: RL.apply_affine(PD_, RL.apply_affine(Pt, np.atleast_2d(xy)))
    reg.append(dict(sheet=tag, drawing_no=dwg[0] if dwg else "", title=title, source_pdf=d["file"], page=d["page"],
                    shift_x_pt=Pt[2, 0], shift_y_pt=Pt[2, 1], boundary_rmse_pt=RL.rmse(rt), boundary_max_pt=float(np.hypot(*rt.T).max()),
                    boundary_rmse_m=RL.rmse(rt) * np.hypot(*PD_[0]), free_scale=float(np.hypot(*Ps[0])),
                    free_rotation_deg=float(np.degrees(np.arctan2(Ps[0, 1], Ps[0, 0])))))
    # --- labels
    sheet_ids = set()
    for t in d["texts"]:
        m = re.match(r"^\s*(BH\d{3}[A-Z]?)(?:\s+R(\d))?", t["s"])
        if not m or t["x"] > 615 or t["font"] != "/Arial-BoldMT":
            continue
        e, n = to_bng([t["x"], t["y"]])[0]
        hid = m.group(1)
        key = "BH014" if hid == "BH014D" else hid       # Drawing 4 prints BH014; the monitoring labels use BH014D for the deep pipe
        sheet_ids.add(key)
        v = VB[VB.label_read == key]
        row = dict(sheet=tag, drawing_no=dwg[0] if dwg else "", label=t["s"].strip(), hole_id=hid, x_pt=t["x"], y_pt=t["y"], anchor_E=e, anchor_N=n)
        if len(v) == 1:
            row.update(hole_E=float(v.easting.iloc[0]), hole_N=float(v.northing.iloc[0]))
            row["off_E"] = e - row["hole_E"]; row["off_N"] = n - row["hole_N"]; row["off_m"] = float(np.hypot(row["off_E"], row["off_N"]))
        dd = np.hypot(VB.easting - e, VB.northing - n)
        row["nearest_routeD_hole"] = VB.label_read[dd.idxmin()]; row["nearest_is_same_id"] = bool(VB.label_read[dd.idxmin()] == key)
        labs.append(row)
    # --- raster symbols on this sheet
    mos = [m for m in os.listdir(RL.MOS) if m.startswith(tag + "_") and m.endswith(".json")]
    S, meta = RL.detect_symbols(mos[0][:-5])
    S = S[S.cls.str.startswith("BH_")].copy()
    en = to_bng(S[["x_pt", "y_pt"]].to_numpy()); S["E"], S["N"] = en[:, 0], en[:, 1]
    found = set()
    for _, s in S.iterrows():
        cand = VB[VB.legend_class == s.cls]
        dd = np.hypot(cand.easting - s.E, cand.northing - s.N)
        if len(dd) and dd.min() < 2.5:
            j = dd.idxmin(); found.add(VB.label_read[j])
            symrows.append(dict(sheet=tag, cls=s.cls, sym_id=VB.sym_id[j], hole_id=VB.label_read[j], E_raster=s.E, N_raster=s.N,
                                dE=s.E - VB.easting[j], dN=s.N - VB.northing[j], d_m=float(dd.min())))
        else:
            unm.append(dict(sheet=tag, drawing_no=dwg[0] if dwg else "", cls=s.cls, E_raster=s.E, N_raster=s.N, area_px=s.area, w_px=s.w, h_px=s.h,
                            nearest_routeD_same_class_m=float(dd.min()) if len(dd) else np.nan))
    setchk.append(dict(sheet=tag, drawing_no=dwg[0] if dwg else "", title=title, n_labels=len(sheet_ids), n_symbols_matched=len(found),
                       labels_subset_of_symbols=bool((sheet_ids - {"BH036A"}) <= found),
                       in_labels_not_in_symbols=" ".join(sorted(sheet_ids - found)), in_symbols_not_in_labels=" ".join(sorted(found - sheet_ids))))

R = pd.DataFrame(reg); R.round(4).to_csv(os.path.join(ROOT, "checks", "routeB_sheet_registration.csv"), index=False)
L = pd.DataFrame(labs)
SY = pd.DataFrame(symrows); SY.round(3).to_csv(os.path.join(ROOT, "checks", "routeB_symbols_vs_routeD.csv"), index=False)
U = pd.DataFrame(unm); U.round(3).to_csv(os.path.join(ROOT, "checks", "routeB_unmatched_symbols.csv"), index=False)
C = pd.DataFrame(setchk); C.to_csv(os.path.join(ROOT, "checks", "routeB_id_set_check.csv"), index=False)

print("sheets:", len(R), " boundary registration rmse (m): max", round(R.boundary_rmse_m.max(), 3),
      " free scale range", round(R.free_scale.min(), 5), round(R.free_scale.max(), 5))
Lk = L.dropna(subset=["off_m"])
off = Lk[["off_E", "off_N"]].to_numpy()
med_off = np.median(off, 0)                    # typical label placement: first text line starts above the point
resid = off - med_off
Pa, ra = RL.fit_affine(Lk[["anchor_E", "anchor_N"]].to_numpy(), Lk[["hole_E", "hole_N"]].to_numpy())

# ID test that needs no reading by eye: anchor minus the typical offset -> nearest Route D borehole
L["pred_E"] = L.anchor_E - med_off[0]; L["pred_N"] = L.anchor_N - med_off[1]
near, dnear = [], []
for _, r in L.iterrows():
    dd = np.hypot(VB.easting - r.pred_E, VB.northing - r.pred_N)
    near.append(VB.label_read[dd.idxmin()]); dnear.append(float(dd.min()))
L["nearest_routeD_hole_after_offset"] = near; L["nearest_d_m"] = dnear
key = L.hole_id.replace({"BH014D": "BH014"})
L["nearest_is_same_id"] = L.nearest_routeD_hole_after_offset == key
L.round(3).to_csv(os.path.join(ROOT, "checks", "routeB_labels.csv"), index=False)
per_id = L.assign(key=key).groupby("key").agg(n_labels=("sheet", "size"), n_confirm=("nearest_is_same_id", "sum"),
                                              nearest_seen=("nearest_routeD_hole_after_offset", lambda x: " ".join(sorted(set(x)))),
                                              pred_E=("pred_E", "median"), pred_N=("pred_N", "median")).reset_index()
per_id.round(2).to_csv(os.path.join(ROOT, "checks", "routeB_id_confirmation.csv"), index=False)

# BH036A: the labels sit on the Made Ground symbol that Drawing 4 labels BH036; raster position of that symbol per sheet
sheets36 = set(L[L.hole_id == "BH036A"].sheet)
b36 = SY[(SY.hole_id == "BH036") & SY.sheet.isin(sheets36)]
bh036a = dict(n_sheets_with_label=len(sheets36), n_sheets_symbol_found=int(len(b36)),
              raster_E=float(b36.E_raster.mean()), raster_N=float(b36.N_raster.mean()),
              raster_spread_max_m=float(np.hypot(b36.E_raster - b36.E_raster.mean(), b36.N_raster - b36.N_raster.mean()).max()),
              label_pred_E=float(L[L.hole_id == "BH036A"].pred_E.median()), label_pred_N=float(L[L.hole_id == "BH036A"].pred_N.median()),
              routeD_BH036_E=float(VB[VB.label_read == "BH036"].easting.iloc[0]), routeD_BH036_N=float(VB[VB.label_read == "BH036"].northing.iloc[0]))

summ = dict(n_sheets=int(len(R)), n_labels_total=int(len(L)), n_distinct_hole_ids=int(key.nunique()),
            sheet_registration=dict(boundary_rmse_m_max=float(R.boundary_rmse_m.max()), free_scale_min=float(R.free_scale.min()),
                                    free_scale_max=float(R.free_scale.max())),
            label_anchor_minus_hole=dict(n=int(len(Lk)), median_E=float(med_off[0]), median_N=float(med_off[1]),
                                         raw_rmse_m=RL.rmse(off), raw_max_m=float(np.hypot(*off.T).max())),
            after_removing_median_offset=dict(rmse_m=RL.rmse(resid), median_m=float(np.median(np.hypot(*resid.T))),
                                              p95_m=float(np.percentile(np.hypot(*resid.T), 95)), max_m=float(np.hypot(*resid.T).max()),
                                              share_within_5m=float((np.hypot(*resid.T) <= 5).mean())),
            affine_fit_anchor_to_hole=dict(rmse_m=RL.rmse(ra), max_m=float(np.hypot(*ra.T).max())),
            id_test=dict(labels_nearest_is_same_id=int(L.nearest_is_same_id.sum()), labels_total=int(len(L)),
                         ids_confirmed_on_every_label=int((per_id.n_confirm == per_id.n_labels).sum()),
                         ids_confirmed_on_some_label=int(((per_id.n_confirm > 0) & (per_id.n_confirm < per_id.n_labels)).sum()),
                         ids_never_confirmed=" ".join(per_id[per_id.n_confirm == 0].key)),
            raster_symbols_vs_routeD=dict(n=int(len(SY)), rmse_m=float(np.sqrt((SY.d_m ** 2).mean())), max_m=float(SY.d_m.max()),
                                          by_class_rmse_m={k: float(np.sqrt((g.d_m ** 2).mean())) for k, g in SY.groupby("cls")}),
            BH036A=bh036a)
json.dump(summ, open(os.path.join(ROOT, "checks", "routeB_label_offset_summary.json"), "w"), indent=1)
print(json.dumps(summ, indent=1))
print(per_id[per_id.n_confirm < per_id.n_labels].to_string(index=False))
