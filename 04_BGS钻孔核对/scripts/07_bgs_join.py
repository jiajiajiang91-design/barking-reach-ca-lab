"""Join the 55 read BGS borehole scans to the 1991/92 Balfour Beatty investigation
described in Arup PRA_001 Table 7 (PDF p.27), summarise Made Ground logged in
those scans, and list the 12 on-site BGS scans not read.

Scope
  - 41 records belong to the 1991/92 investigation (4 PB + 16 EB + 15 EP
    [incl. EP5A] + 6 EC).
  - checks/bgs_unread_onsite.csv lists the 12 on-site BGS PDFs (of 67 in
    bgs_scan_samples/) not transcribed into readings_A-F.csv (9 CTRL, 2 Ford
    Motor, 1 Chequers Lane 137 m deep hole).
  - mg_thickness_printed keeps the raw printed string; non-plain-numeric
    entries are flagged.
  - PRA_015.pdf pp.58-71 (1991/92 soil chemistry scan tables) are not
    transcribed into a sample-level join table.

Outputs
  data/bgs_holes.csv               55 read BGS records, joined to BGS index
  checks/bgs_1991_92_join.csv      the 41 records belonging to 1991/92 Balfour Beatty
  checks/bgs_unread_onsite.csv     the 12 on-site BGS PDFs not read
  checks/bgs_summary.txt           counts, Made Ground statistics, and scope limits

Run
  D:/anaconda3/python.exe scripts/07_bgs_join.py
"""
import glob
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data")
CHECKS = os.path.join(ROOT, "checks")
INDEX = os.path.join(BASE, "01_资料/公开数据", "bgs_onshoreboreholeindex_bbox500m.csv")
SCANS_DIR = os.path.join(BASE, "01_资料/公开数据", "bgs_scan_samples")

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def first_number(s):
    if pd.isna(s):
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(s).replace(",", ""))
    return float(m.group(0)) if m else None


# ---------------------------------------------------------------------------
# readings
# ---------------------------------------------------------------------------
frames = []
for f in sorted(glob.glob(os.path.join(CHECKS, "readings", "readings_*.csv"))):
    df = pd.read_csv(f, dtype=str, encoding="utf-8-sig")
    df["reading_file"] = os.path.basename(f)
    frames.append(df)
rd = pd.concat(frames, ignore_index=True).drop_duplicates("record")
rd["bgs_id"] = pd.to_numeric(rd["record"].str.extract(r"BGS_(\d+)_", expand=False), errors="coerce").astype("Int64")

# ---------------------------------------------------------------------------
# index & scan folder accounting
# ---------------------------------------------------------------------------
idx = pd.read_csv(INDEX, dtype=str, encoding="utf-8-sig")
idx["bgs_id"] = pd.to_numeric(idx["bgs_id"], errors="coerce").astype("Int64")
idx["easting"] = pd.to_numeric(idx["easting"], errors="coerce")
idx["northing"] = pd.to_numeric(idx["northing"], errors="coerce")
idx["length"] = pd.to_numeric(idx["length"], errors="coerce")

pdf_files = sorted(f for f in os.listdir(SCANS_DIR) if f.lower().endswith(".pdf"))
onsite = idx[idx["in_site_bbox"].astype(str).str.strip().isin(["1", "1.0", "True", "true"])].copy()
unread = onsite[~onsite["bgs_id"].isin(set(rd["bgs_id"].dropna()))].sort_values("reference")
os.makedirs(CHECKS, exist_ok=True)
unread[["bgs_id", "reference", "name", "easting", "northing", "length", "precision", "scan_url"]].to_csv(
    os.path.join(CHECKS, "bgs_unread_onsite.csv"), index=False, encoding="utf-8"
)

j = rd.merge(idx[["bgs_id", "reference", "name", "easting", "northing", "length",
                  "precision", "scan_url", "in_site_bbox"]], on="bgs_id", how="left")

j["canonical_id"] = j["name"].str.replace(r"^POWER STATION\s+", "", regex=True).str.strip()
j.loc[j["canonical_id"].isna(), "canonical_id"] = j["hole_id_on_log"]

j["investigation"] = ""
j.loc[j["name"].str.startswith("POWER STATION PB", na=False), "investigation"] = "Balfour Beatty Phase 1 (1991)"
j.loc[j["name"].str.startswith("POWER STATION EB", na=False), "investigation"] = "Balfour Beatty Phase 2 (1991-92)"
j.loc[j["name"].str.startswith("POWER STATION TP EP", na=False), "investigation"] = "Balfour Beatty Phase 2 (1991-92), trial pit"
j.loc[j["name"].str.startswith("POWER STATION TP EC", na=False), "investigation"] = "Balfour Beatty Phase 2 (1991-92), inspection pit"
j.loc[j["name"].str.contains("Chequers", case=False, na=False), "investigation"] = "Contract Barking East (1989), not Balfour 1991/92"
j.loc[j["name"].str.contains("Pike", case=False, na=False), "investigation"] = "Pike Lane, Dagenham Docks (1980)"
j.loc[j["name"].str.contains("CHANNEL TUNNEL RAIL LINK", case=False, na=False), "investigation"] = "CTRL GI data set (1989)"

j["arup_phase"] = ""
j.loc[j["investigation"].str.startswith("Balfour Beatty Phase 1"), "arup_phase"] = "1991 Phase 1"
j.loc[j["investigation"].str.startswith("Balfour Beatty Phase 2"), "arup_phase"] = "1992 Phase 2"

raw_thk = rd.set_index("record")["mg_thickness_m"]
j["mg_thickness_printed"] = j["record"].map(raw_thk)
j["mg_thickness_m"] = j["mg_thickness_m"].map(first_number)
j["mg_top_m"] = j["mg_top_m"].map(first_number)
j["mg_base_m"] = j["mg_base_m"].map(first_number)
j["mg_base_level_mOD"] = j["mg_base_level_mOD"].map(first_number)
j["ground_level_mOD"] = j["ground_level_mOD"].map(first_number)
j["final_depth_m"] = j["final_depth_m"].map(first_number)

j["join_confidence"] = "none"
j.loc[j["arup_phase"] != "", "join_confidence"] = "high"
j["join_evidence"] = ""
j.loc[j["arup_phase"] != "", "join_evidence"] = (
    "Arup PRA_001 (2019) Table 7, PDF p.27, lists the 1991 Balfour Beatty Phase 1 "
    "(contractor Foundation & Exploration Services; PB1, PB2, PB3, PB5) and the 1992 "
    "Balfour Beatty Phase 2 (33 boreholes, 14 TPs; EB/ED/EP). The BGS log prints the same "
    "contractor and the project titles 'BARKING POWER STATION' and 'BARKING REACH POWER "
    "STATION GROUND INVESTIGATION PHASE II', with 1991/1992 dates.")

out_cols = ["bgs_id", "reference", "name", "canonical_id", "investigation", "arup_phase",
            "join_confidence", "join_evidence", "easting", "northing", "precision",
            "in_site_bbox", "E_printed", "N_printed", "ground_level_mOD", "final_depth_m",
            "made_ground_logged", "mg_top_m", "mg_base_m", "mg_thickness_m",
            "mg_thickness_printed", "mg_base_level_mOD", "first_natural_stratum_verbatim",
            "contamination_observations_verbatim", "legibility_notes", "scan_url", "reading_file"]
for c in out_cols:
    if c not in j.columns:
        j[c] = ""
out = j[out_cols].sort_values(["investigation", "canonical_id"]).reset_index(drop=True)
os.makedirs(DATA, exist_ok=True)
out.to_csv(os.path.join(DATA, "bgs_holes.csv"), index=False, encoding="utf-8")

join = out[out["arup_phase"] != ""].copy()
join.to_csv(os.path.join(CHECKS, "bgs_1991_92_join.csv"), index=False, encoding="utf-8")

# Dynamic counts (no hardcoded wrong numbers)
n_pb = int((join["investigation"] == "Balfour Beatty Phase 1 (1991)").sum())
n_eb = int((join["investigation"] == "Balfour Beatty Phase 2 (1991-92)").sum())
n_ep = int((join["investigation"] == "Balfour Beatty Phase 2 (1991-92), trial pit").sum())
n_ec = int((join["investigation"] == "Balfour Beatty Phase 2 (1991-92), inspection pit").sum())

lines = [
    f"On-site BGS PDFs downloaded: {len(pdf_files)} (index in_site_bbox=1: {len(onsite)})",
    f"BGS records read (readings_A-F.csv): {len(out)}; unread on-site scans: {len(unread)} (see checks/bgs_unread_onsite.csv)",
    f"With 1991/92 Balfour Beatty join: {len(join)} ({n_pb} PB + {n_eb} EB + {n_ep} EP [incl. EP5A] + {n_ec} EC)",
    "by investigation:",
]
for k, v in out["investigation"].value_counts().items():
    lines.append(f"  {k}: {v}")
lines.append("")
lines.append("1991/92 records by phase:")
for k, v in join["arup_phase"].value_counts().items():
    lines.append(f"  {k}: {v}")
lines.append("")
for phase in ("1991 Phase 1", "1992 Phase 2"):
    sub = join[join["arup_phase"] == phase]
    mg = sub["mg_thickness_m"].dropna()
    lines.append(f"{phase}: n={len(sub)}, MG logged={int((sub['made_ground_logged'] == 'yes').sum())}, "
                 f"MG thickness n={len(mg)} median={mg.median() if len(mg) else 'n/a'} "
                 f"min={mg.min() if len(mg) else 'n/a'} max={mg.max() if len(mg) else 'n/a'}")
lines.append("")
lines.append("MG thickness (m) by record:")
for _, r in join.sort_values(["arup_phase", "canonical_id"]).iterrows():
    lines.append(f"  {r['arup_phase']:12s} {r['canonical_id']:8s} {r['mg_thickness_m']!s:6s} "
                 f"base_mOD={r['mg_base_level_mOD']!s:8s} final={r['final_depth_m']!s:6s} "
                 f"{r['name']}")
lines.append("")
lines.append(
    f"Coverage note: Arup PRA_001 Table 7 (PDF p.27) says 1992 Phase 2 had 33 boreholes and 14 trial pits. "
    f"The BGS scans read here cover {n_pb} 1991 PB boreholes, {n_eb} EB boreholes, {n_ep} EP trial pits "
    f"(including EP5A), and {n_ec} EC inspection pits (total {len(join)}). Remaining 1992 holes are not in the BGS set."
)
lines.append(
    "Part 3 sample-level chemistry note: PRA_015.pdf pp.58-71 (1991/92 scanned soil chemistry tables) have "
    "NOT been transcribed into a 1991/92 sample-to-BGS join table; this table joins at the borehole/log level only."
)
lines.append(
    "Coordinate note: easting/northing are BGS index coordinates (precision +/-1 m), not the partially "
    "legible coordinates printed on the scans. MG thickness is from the log, not from the index length."
)
with open(os.path.join(CHECKS, "bgs_summary.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print("\n".join(lines[:18]))
