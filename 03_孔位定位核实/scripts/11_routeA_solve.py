"""Route A, step 2.  Pixel->BNG per plot from the detected tick marks and the tick values, borehole dot coordinates,
agreement between sheets, and comparison with Route D for the same hole IDs.
Outputs: checks/routeA_axis_fits.csv, checks/routeA_per_sheet.csv, checks/routeA_per_hole.csv
Run:  D:/anaconda3/python.exe scripts/11_routeA_solve.py
"""
import os
import numpy as np
import pandas as pd
import rasterlib as RL

ROOT = RL.ROOT
T = pd.read_csv(os.path.join(ROOT, "work", "routeA_ticks_detected.csv"))
D = pd.read_csv(os.path.join(ROOT, "work", "routeA_dots_detected.csv"))
TV = pd.read_csv(os.path.join(ROOT, "data_input", "routeA_ticks.csv"))
REF = pd.read_csv(os.path.join(ROOT, "data_input", "routeA_labels_reference.csv"))

fits, rows = [], []
for img, g in T.groupby("image"):
    co = {}
    for ax in ("E", "N"):
        t = g[g.axis == ax].sort_values("k"); tv = TV[(TV.image == img) & (TV.axis == ax)].iloc[0]
        val = tv.value_at_k0 + tv.step_per_k * t.k.to_numpy()
        a, b = np.polyfit(t.pix.to_numpy(), val, 1)
        res = a * t.pix.to_numpy() + b - val
        co[ax] = (a, b)
        fits.append(dict(image=img, axis=ax, n_ticks=len(t), m_per_px=a, offset=b, max_abs_tick_residual_m=float(np.abs(res).max())))
    d = D[D.image == img]
    for _, r in d.iterrows():
        rows.append(dict(image=img, col=r.col, row=r["row"], easting=co["E"][0] * r.col + co["E"][1], northing=co["N"][0] * r["row"] + co["N"][1]))
F = pd.DataFrame(fits); F.round(5).to_csv(os.path.join(ROOT, "checks", "routeA_axis_fits.csv"), index=False)
print(F.round(4).to_string(index=False))
S = pd.DataFrame(rows)

# labels: reference sheet by north-to-south rank, other sheets by nearest reference position (<= 5 m)
refimg = REF.image.iloc[0]
r0 = S[S.image == refimg].sort_values("northing", ascending=False).reset_index(drop=True)
assert len(r0) == len(REF), "reference sheet: number of detected dots differs from number of labels read"
r0["hole_id"] = REF.sort_values("rank_north_to_south").label_read.to_numpy()
S["hole_id"] = ""; S["d_ref_m"] = np.nan
for i, r in S.iterrows():
    dd = np.hypot(r0.easting - r.easting, r0.northing - r.northing)
    if dd.min() <= 5.0:
        S.loc[i, "hole_id"] = r0.hole_id[dd.idxmin()]; S.loc[i, "d_ref_m"] = dd.min()
print("dots without a label match:", int((S.hole_id == "").sum()), "of", len(S))
S.round(3).to_csv(os.path.join(ROOT, "checks", "routeA_per_sheet.csv"), index=False)

# per hole: mean over sheets, spread = largest distance of a sheet value from the mean
V = pd.read_csv(os.path.join(ROOT, "work", "routeD_symbols.csv")).merge(
    pd.read_csv(os.path.join(ROOT, "data_input", "label_transcription_drawing4.csv")), on="sym_id")
V["hole_id"] = V.label_read.replace({"BH014": "BH014D"})
out = []
for hid, g in S[S.hole_id != ""].groupby("hole_id"):
    e, n = g.easting.mean(), g.northing.mean()
    spread = float(np.hypot(g.easting - e, g.northing - n).max())
    v = V[V.hole_id == hid]
    row = dict(hole_id=hid, n_sheets=len(g), easting_A=e, northing_A=n, spread_max_m=spread,
               sd_E_m=float(g.easting.std(ddof=1)) if len(g) > 1 else np.nan, sd_N_m=float(g.northing.std(ddof=1)) if len(g) > 1 else np.nan)
    if len(v) == 1:
        row.update(easting_D=float(v.easting.iloc[0]), northing_D=float(v.northing.iloc[0]))
        row["dE_A_minus_D"] = e - row["easting_D"]; row["dN_A_minus_D"] = n - row["northing_D"]
        row["d_A_D_m"] = float(np.hypot(row["dE_A_minus_D"], row["dN_A_minus_D"]))
    out.append(row)
H = pd.DataFrame(out)
H.round(3).to_csv(os.path.join(ROOT, "checks", "routeA_per_hole.csv"), index=False)
print(H.round(2).to_string(index=False))
d = H.d_A_D_m.dropna()
print(f"\nRoute A vs Route D, {len(d)} holes: mean dE {H.dE_A_minus_D.mean():.2f}  mean dN {H.dN_A_minus_D.mean():.2f}  "
      f"RMSE {np.sqrt((d**2).mean()):.2f} m  max {d.max():.2f} m")
print(f"between-sheet spread: median {H.spread_max_m.median():.2f} m  max {H.spread_max_m.max():.2f} m")
