"""Route C.  Drawing 4 "As-built exploratory locations" (Seg001 p94) is a 150 dpi raster inside the map frame.
Detect the symbols in the raster (colour blobs for boreholes/trenches, dark checker blobs for trial pits),
convert pixel centroids to page points with the exact placement matrices, match them to the vector symbols of
Route D by geometry, and fit page->BNG.  The residuals quantify (a) how well a raster-only route works and
(b) whether Drawing 4 (as-built, Dec 2020) and file note Drawing 1 (Oct 2021) plot the same positions.
Outputs: work/routeC_d04_symbols.csv, checks/routeC_d04_vs_routeD.csv, checks/routeC_fit_summary.json
Run:  D:/anaconda3/python.exe scripts/08_routeC_raster_symbols.py
"""
import os, json
import numpy as np
import pandas as pd
import rasterlib as RL

ROOT = RL.ROOT
LEG, detect = RL.LEG, RL.detect_symbols

def match_and_fit(D, V, tol_m=3.0, scale_denominator=2000):
    """Match detections (page points) to Route D symbols (BNG) with same class by translation voting at 1:2,000."""
    s = scale_denominator * 0.0254 / 72
    A = D[["x_pt", "y_pt"]].to_numpy(); B = V[["easting", "northing"]].to_numpy()
    votes = (B[None] - s * A[:, None]).reshape(-1, 2)
    # coarse 2 m histogram vote, then refine
    key = np.round(votes / 2).astype(int)
    uniq, cnt = np.unique(key, axis=0, return_counts=True)
    t0 = uniq[cnt.argmax()] * 2.0
    t0 = votes[np.hypot(*(votes - t0).T) < 3].mean(0)
    pred = s * A + t0
    dist = np.hypot(pred[:, None, 0] - B[None, :, 0], pred[:, None, 1] - B[None, :, 1])
    same = D.cls.to_numpy()[:, None] == V.legend_class.to_numpy()[None, :]
    dist_c = np.where(same, dist, np.inf)
    j = dist_c.argmin(1); dmin = dist_c.min(1)
    ok = dmin < tol_m
    return j, ok, dmin, t0

if __name__ == "__main__":
    V = pd.read_csv(os.path.join(ROOT, "work", "routeD_symbols.csv"))
    D, meta = detect("D04_Image_3")
    print("raw detections:", D.cls.value_counts().to_dict())
    j, ok, dmin, t0 = match_and_fit(D, V)
    D["sym_id"] = np.where(ok, V.sym_id.to_numpy()[j], "")
    M = D[ok].copy()
    dup = M.sym_id.duplicated(keep=False)
    print("matched:", int(ok.sum()), "of", len(V), "vector symbols; unmatched detections:", int((~ok).sum()), "; duplicate matches:", int(dup.sum()))
    Vm = V.set_index("sym_id").loc[M.sym_id]
    src = M[["x_pt", "y_pt"]].to_numpy(); dst = Vm[["easting", "northing"]].to_numpy()
    summ = {}
    for nm, (P, res) in {"translation_fixed_scale_1to2000": RL.fit_translation(src, dst, 2000 * 0.0254 / 72),
                         "similarity": RL.fit_similarity(src, dst), "affine": RL.fit_affine(src, dst)}.items():
        e = np.hypot(res[:, 0], res[:, 1])
        summ[nm] = dict(n=len(src), rmse_m=RL.rmse(res), max_m=float(e.max()), p95_m=float(np.percentile(e, 95)), matrix=P.tolist(),
                        scale_m_per_pt=float(np.hypot(P[0, 0], P[0, 1])), rotation_deg=float(np.degrees(np.arctan2(P[0, 1], P[0, 0]))))
        print(f"{nm:34s} n {len(src)} rmse {RL.rmse(res):.3f} m  p95 {np.percentile(e,95):.3f}  max {e.max():.3f} m  scale {summ[nm]['scale_m_per_pt']:.6f} rot {summ[nm]['rotation_deg']:.4f}")
    P, res = RL.fit_similarity(src, dst)
    px_m = meta["width_pt"] / meta["width_px"] * summ["similarity"]["scale_m_per_pt"]
    summ["pixel_size_m"] = px_m
    summ["missing_vector_symbols"] = sorted(set(V.sym_id) - set(M.sym_id))
    summ["unmatched_detections"] = D[~ok][["cls", "col", "row", "area"]].round(1).to_dict("records")
    print("pixel size (m):", round(px_m, 3), " vector symbols with no raster detection:", summ["missing_vector_symbols"])
    json.dump(summ, open(os.path.join(ROOT, "checks", "routeC_fit_summary.json"), "w"), indent=1)
    EN = RL.apply_affine(P, D[["x_pt", "y_pt"]].to_numpy())
    D["easting_C"], D["northing_C"] = EN[:, 0], EN[:, 1]
    D.round(3).to_csv(os.path.join(ROOT, "work", "routeC_d04_symbols.csv"), index=False)
    M = D[ok].merge(V[["sym_id", "kind", "easting", "northing"]], on="sym_id")
    M["dE_m"] = M.easting_C - M.easting; M["dN_m"] = M.northing_C - M.northing; M["d_m"] = np.hypot(M.dE_m, M.dN_m)
    M[["sym_id", "kind", "cls", "col", "row", "x_pt", "y_pt", "easting_C", "northing_C", "easting", "northing", "dE_m", "dN_m", "d_m"]] \
        .sort_values("sym_id").round(3).to_csv(os.path.join(ROOT, "checks", "routeC_d04_vs_routeD.csv"), index=False)
    print(M.groupby("kind").d_m.describe().round(3))
