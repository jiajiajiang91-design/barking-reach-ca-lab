"""What the measured data say about the Made Ground, indicator by indicator.

For every indicator that has a criterion in a document we hold, count Phase 1 Made Ground samples and
holes above it, where they are (Arup zone) and how deep. Nothing is interpolated and no level is assigned.
  health criteria for a park      final C4SL, Public Open Space 2 (02_实测数据提取/data/c4sl_values.csv): six substances
  commercial criteria             C4SL commercial for the same six; Arup commercial GAC for cyanide, three PAHs
                                  and PCB 118 (data/other_criteria.csv, values printed in the Arup report)
  asbestos                        detected / not detected (no generic criterion exists); 0.1 % is the
                                  hazardous-waste line named by Arup (Seg001 p.68-69)
  total petroleum hydrocarbons    1,000 mg/kg, hazardous-waste line (waste classification, not a health criterion)

Inputs (read only): 02_实测数据提取/data/phase1_soil_long.csv, 02_实测数据提取/data/c4sl_values.csv, 06_网格与起始状态/checks/grid_zone_vs_hole_zone.csv,
                    data/other_criteria.csv, data/ea_matrix_options.csv (written by 00_read_ea_matrix.py)
Outputs: checks/indicator_summary.csv, checks/location_flags.csv, checks/asbestos_by_depth.csv, checks/families_by_depth.csv,
         checks/holes_by_matrix_group.csv, checks/hole_groups.csv, checks/site_picture_log.txt
No random numbers. Run: D:/anaconda3/python.exe -X utf8 -I scripts/01_site_picture.py
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
D_MEASURED = os.path.join(BASE, "02_实测数据提取", "data")
os.makedirs(os.path.join(ROOT, "checks"), exist_ok=True)
LOG = open(os.path.join(ROOT, "checks", "site_picture_log.txt"), "w", encoding="utf-8")


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.write(s + "\n")


ZONES = ["North", "Central", "Texaco", "Breach"]
d = pd.read_csv(os.path.join(D_MEASURED, "phase1_soil_long.csv"))
d = d[d.strata == "MG"].copy()
hz = pd.read_csv(os.path.join(BASE, "06_网格与起始状态", "checks", "grid_zone_vs_hole_zone.csv")).set_index("hole_id").grid_zone
d["zone"] = d.hole_id.map(hz)
samples = d[["sample_col_index", "hole_id", "depth_m", "zone"]].drop_duplicates("sample_col_index").set_index("sample_col_index")
say("Phase 1 Made Ground: samples", len(samples), "; holes", samples.hole_id.nunique(), "; determinands", d.determinand.nunique(),
    "; holes without a zone:", sorted(samples[samples.zone.isna()].hole_id.unique()))

c4 = pd.read_csv(os.path.join(D_MEASURED, "c4sl_values.csv"))
c4 = c4[c4.value_type == "final C4SL"]
C4NAME = {"Arsenic": r"^Arsenic \(aqua regia extractable\)$", "Lead": r"^Lead \(aqua regia extractable\)$", "Benzo(a)pyrene": r"^Benzo\(a\)pyrene$",
          "Cadmium": r"^Cadmium \(aqua regia extractable\)$", "Chromium VI": r"^Chromium \(hexavalent\)$", "Benzene": r"^Benzene$"}
IND = []                                   # (indicator, family, regex, value, basis)
for sub, rx in C4NAME.items():
    for use, fam in (("POSpark", "health, park"), ("commercial", "health, commercial")):
        v = float(c4[(c4.substance == sub) & (c4.land_use == use)].value.iloc[0])
        IND.append((sub, fam, rx, v, "final C4SL " + use))
oc = pd.read_csv(os.path.join(ROOT, "data", "other_criteria.csv"))
for _, q in oc.iterrows():
    IND.append((q.indicator, "health, commercial", q.determinand_regex, float(q.value), q.basis))


def series(rx):                            # one value per sample: the highest detected value; results below the
    m = d[d.determinand.str.match(rx)].copy()        # detection limit count as tested but never as above a criterion
    m["v"] = m.value_num.where(m.below_lod == 0)
    return m.groupby("sample_col_index").v.max()


tph = d[d.det_id.isin(["A073", "A084"])].groupby("sample_col_index").value_num.sum(min_count=1).dropna()
asb = d[d.det_id == "A005"].set_index("sample_col_index").value_raw
asbq = pd.to_numeric(d[d.det_id == "A007"].set_index("sample_col_index").value_raw.astype(str).str.replace("<", "").str.strip(), errors="coerce")
ROWS, FLAG = [], pd.DataFrame(index=samples.index)


def add(ind, fam, basis, value, tested, above, maxv):
    key = "%s | %s" % (ind, basis)
    FLAG[key] = False; FLAG.loc[above, key] = True
    s = samples.loc[above]
    r = dict(indicator=ind, family=fam, criterion=value, basis=basis, samples_tested=len(tested), samples_above=len(above),
             share=round(len(above) / max(len(tested), 1), 3), holes_tested=samples.loc[tested].hole_id.nunique(), holes_above=s.hole_id.nunique(),
             max_value=maxv, depth_min=s.depth_m.min(), depth_median=s.depth_m.median(), depth_max=s.depth_m.max(),
             above_within_0p6m=int((s.depth_m <= 0.6).sum()), above_within_1m=int((s.depth_m <= 1.0).sum()))
    for z in ZONES:
        r["holes_above_" + z] = s[s.zone == z].hole_id.nunique()
    ROWS.append(r)


for ind, fam, rx, v, basis in IND:
    x = series(rx)
    if len(x) == 0:
        say("no determinand matches", ind, rx); continue
    add(ind, fam, basis, v, x.index, x.index[x >= v], float(x.max()))        # NaN >= v is False
add("Asbestos", "asbestos", "detected in screen", np.nan, asb.index, asb.index[asb == "Detected"], np.nan)
add("Asbestos", "asbestos", "quantified at or above 0.1 % (hazardous-waste line)", 0.1, asbq.dropna().index, asbq.index[asbq >= 0.1], float(asbq.max()))
add("Total petroleum hydrocarbons", "waste classification", "hazardous-waste line (WM3)", 1000.0, tph.index, tph.index[tph >= 1000], float(tph.max()))
S = pd.DataFrame(ROWS)
S.to_csv(os.path.join(ROOT, "checks", "indicator_summary.csv"), index=False)
say("\n== indicators (Made Ground samples) ==")
say(S[["indicator", "basis", "criterion", "samples_tested", "samples_above", "holes_above", "max_value", "depth_median", "above_within_1m"]].to_string(index=False))
say("\nholes above, by zone:")
say(S[["indicator", "basis"] + ["holes_above_" + z for z in ZONES]].to_string(index=False))

# ---------------------------------------------------------------- locations
fam = {"%s | %s" % (r["indicator"], r["basis"]): r["family"] for r in ROWS}
groups = {"park_health": [k for k in FLAG if fam[k] == "health, park"],
          "commercial_health": [k for k in FLAG if fam[k] == "health, commercial"],
          "asbestos_detected": ["Asbestos | detected in screen"],
          "hazardous_waste_line": ["Asbestos | quantified at or above 0.1 % (hazardous-waste line)", "Total petroleum hydrocarbons | hazardous-waste line (WM3)"]}
F = pd.DataFrame({g: FLAG[ks].any(axis=1) for g, ks in groups.items()})
F["hole_id"] = samples.hole_id; F["zone"] = samples.zone; F["depth_m"] = samples.depth_m
H = F.groupby("hole_id").agg(zone=("zone", "first"), samples=("depth_m", "size"), park_health=("park_health", "any"),
                             commercial_health=("commercial_health", "any"), asbestos_detected=("asbestos_detected", "any"),
                             hazardous_waste_line=("hazardous_waste_line", "any"))
H["any"] = H[list(groups)].any(axis=1)
H["asbestos_only"] = H.asbestos_detected & ~H.park_health & ~H.commercial_health & ~H.hazardous_waste_line
H.to_csv(os.path.join(ROOT, "checks", "location_flags.csv"))
say("\n== holes with Made Ground samples:", len(H), "==")
say("above a park health criterion (six C4SL substances):", int(H.park_health.sum()))
say("above a commercial criterion (C4SL commercial, or Arup GAC for cyanide, PAHs, PCB 118):", int(H.commercial_health.sum()))
say("asbestos detected:", int(H.asbestos_detected.sum()), "; asbestos the only finding:", int(H.asbestos_only.sum()))
say("at a hazardous-waste line (asbestos 0.1 % or petroleum hydrocarbons 1,000 mg/kg):", int(H.hazardous_waste_line.sum()))
say("any of the above:", int(H["any"].sum()), "; none:", int((~H["any"]).sum()))
t = H.groupby("zone")[list(groups) + ["any"]].sum().reindex(ZONES)
t["holes"] = H.groupby("zone").size().reindex(ZONES)
say(t.to_string())

# ---------------------------------------------------------------- asbestos against depth
A = samples.loc[asb.index].copy()
A["detected"] = (asb == "Detected").to_numpy()
A["band"] = pd.cut(A.depth_m, [0, 0.6, 1.0, 2.0, 4.0, 100], labels=["0-0.6 m", "0.6-1 m", "1-2 m", "2-4 m", "over 4 m"], include_lowest=True)
ab = A.groupby("band", observed=False).agg(samples=("detected", "size"), detected=("detected", "sum"))
ab["share"] = (ab.detected / ab.samples).round(2)
ab.to_csv(os.path.join(ROOT, "checks", "asbestos_by_depth.csv"))
say("\n== asbestos screen against depth (Made Ground samples) =="); say(ab.to_string())
q = asbq.dropna()
say("asbestos quantified: %d samples; below 0.001 %%: %d; 0.001 to below 0.01 %%: %d; 0.01 to below 0.1 %%: %d; at or above 0.1 %%: %d; maximum %.3f %%" % (
    len(q), int((d[d.det_id == "A007"].value_raw.astype(str).str.contains("<")).sum()), int(((q >= 0.001) & (q < 0.01)).sum()) - int((d[d.det_id == "A007"].value_raw.astype(str).str.contains("<")).sum()),
    int(((q >= 0.01) & (q < 0.1)).sum()), int((q >= 0.1).sum()), q.max()))
# ---------------------------------------------------------------- every family against depth
BANDS, LABELS = [0, 0.6, 1.0, 2.0, 4.0, 100], ["0-0.6 m", "0.6-1 m", "1-2 m", "2-4 m", "over 4 m"]
F["band"] = pd.cut(F.depth_m, BANDS, labels=LABELS, include_lowest=True)
fb = F.groupby("band", observed=False).agg(samples=("depth_m", "size"), holes=("hole_id", "nunique"), park_health=("park_health", "sum"),
                                           commercial_health=("commercial_health", "sum"), asbestos_detected=("asbestos_detected", "sum"),
                                           hazardous_waste_line=("hazardous_waste_line", "sum"))
fb["any"] = F[list(groups)].any(axis=1).groupby(F.band, observed=False).sum()
fb.to_csv(os.path.join(ROOT, "checks", "families_by_depth.csv"))
say("\n== samples above, by family and depth band (a sample can count in more than one family) =="); say(fb.to_string())
top = F[F.depth_m <= 1.0].groupby("hole_id")[list(groups)].any()
say("holes with a sample within 1 m: %d; of these, above a park health criterion within 1 m: %d; asbestos detected within 1 m: %d; any family within 1 m: %d" % (
    len(top), int(top.park_health.sum()), int(top.asbestos_detected.sum()), int(top.any(axis=1).sum())))
# ---------------------------------------------------------------- holes by contaminant group of the regulator's matrix
EA = {"Arsenic": "Heavy metals", "Lead": "Heavy metals", "Cadmium": "Heavy metals", "Chromium VI": "Heavy metals",
      "Benzo(a)pyrene": "PAHs", "Benzo(a)anthracene": "PAHs", "Benzo(b)fluoranthene": "PAHs", "Dibenz(a,h)anthracene": "PAHs",
      "Benzene": "VOCs", "Total cyanide": "Cyanides", "PCB 118": "PCBs", "Total petroleum hydrocarbons": "Non-halogenated hydrocarbons"}
mx = pd.read_csv(os.path.join(ROOT, "data", "ea_matrix_options.csv"), keep_default_na=False)
mx = mx[mx.media.str.contains("S")]
G = pd.DataFrame(index=samples.index)
for k in FLAG:
    ind, basis = k.split(" | ")
    g = "Asbestos" if basis == "detected in screen" else EA.get(ind)
    if g is not None:
        G[g] = G.get(g, False) | FLAG[k]
G["hole_id"] = samples.hole_id; G["depth_m"] = samples.depth_m
GH = G.groupby("hole_id")[[c for c in G if c not in ("hole_id", "depth_m")]].any()
GT = G[G.depth_m <= 1.0].groupby("hole_id")[list(GH.columns)].any()
rows = []
for g in GH.columns:
    o = mx[mx.group == g]
    rows.append(dict(group=g, holes=int(GH[g].sum()), holes_within_1m=int(GT[g].sum()),
                     holes_also_asbestos=int((GH[g] & GH["Asbestos"]).sum()),
                     biological_soil_options="; ".join(o[o.method == "Biological"].option) or "none",
                     other_soil_options="; ".join(o[o.method != "Biological"].option)))
HG = GH.copy()                                    # one row per hole, read by 24
for g in GH.columns:
    HG[g + " within 1 m"] = GT[g].reindex(HG.index, fill_value=False).astype(bool)
HG["sample within 1 m"] = HG.index.isin(GT.index)
HG["benzo(a)pyrene max mg/kg"] = series(C4NAME["Benzo(a)pyrene"]).groupby(samples.hole_id).max().reindex(HG.index)
HG["asbestos at or above 0.1 %"] = FLAG["Asbestos | quantified at or above 0.1 % (hazardous-waste line)"].groupby(samples.hole_id).any().reindex(HG.index)
HG.insert(0, "zone", samples.drop_duplicates("hole_id").set_index("hole_id").zone.reindex(HG.index))
HG.to_csv(os.path.join(ROOT, "checks", "hole_groups.csv"))
R = pd.DataFrame(rows)
R.to_csv(os.path.join(ROOT, "checks", "holes_by_matrix_group.csv"), index=False)
say("\n== holes with a finding, by contaminant group of the Environment Agency options appraisal matrix ==")
say("(a finding: above a park or commercial criterion; asbestos detected; petroleum hydrocarbons at the hazardous-waste line)")
say(R[["group", "holes", "holes_within_1m", "holes_also_asbestos", "biological_soil_options"]].to_string(index=False))
bio = [g for g in GH.columns if (mx[(mx.group == g) & (mx.method == "Biological")].option.isin(["Biopiles", "Landfarming", "Windrow turning"])).any()]
b = GH[bio].any(axis=1); nb = GH[[g for g in GH.columns if g not in bio]].any(axis=1)
say("groups for which the matrix lists biopiles, landfarming or windrow turning:", bio)
say("holes with a finding in such a group: %d; of these, also a finding in a group without these options: %d; asbestos detected: %d" % (
    int(b.sum()), int((b & nb).sum()), int((b & GH["Asbestos"]).sum())))
say("holes with a finding only in groups without these options: %d" % int((nb & ~b).sum()))
allv = samples.depth_m
say("\ndepth of all Made Ground samples: median %.2f m; within 0.6 m: %d; within 1 m: %d of %d" % (allv.median(), int((allv <= 0.6).sum()), int((allv <= 1).sum()), len(allv)))
LOG.close()
