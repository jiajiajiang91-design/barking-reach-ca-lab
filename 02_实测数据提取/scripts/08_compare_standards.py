"""Sample-level comparison of the Phase 1 and Phase 2 soil results against:
  (a) the commercial generic assessment criteria (GAC) printed in the Arup Phase 1
      screening table,
  (b) the England Category 4 Screening Levels (C4SL) for Commercial, Public Open
      Space 1 (POSresi), and Public Open Space 2 (POSpark).

Scope
  - Phase 2 Chromium VI (13 samples) is included.
  - All 18 used=yes C4SL values are compared (Commercial, POSresi, POSpark),
    alongside the Arup GAC.
  - Counts are given per sample and per distinct hole (n_holes_ge, n_holes_gt);
    data/exceedance_holes.csv lists every exceeding sample.
  - Phase 1 total TPH is CALC_TPH_EC5_EC44 = A073 + A084. Row A085 of Arup
    Appendix F1 adds the single bands and both subtotal levels, so it prints
    about three times the total; A085 is not used as total TPH.
  - TPH summary includes p90, BTEX rows (A052-A056), and checks/tph_top10.csv.
  - Asbestos min/max exclude below_lod rows; quantification bands are
    >0.001%, >=0.001%, >0.01%, >0.1%, with a strata breakdown.

This script produces sample-level audit tables only. It does not interpolate,
assign grid cells, or decide a land use. No random numbers are used.

Inputs
  data/phase1_soil_long.csv        (from 01_parse_phase1.py)
  data/phase1_samples.csv
  data/phase1_determinands.csv
  data/phase2_soil_long.csv        (from 04_parse_phase2.py)
  data/phase2_samples.csv
  data/c4sl_values.csv             (from 07_c4sl_values.py)

Outputs
  data/c4sl_sample_level.csv       every compared result, with flags
  data/exceedance_holes.csv        samples exceeding any compared threshold
  checks/exceedance_summary.csv    counts (samples & distinct holes) by phase/substance/subset/standard
  checks/tph_summary.csv           descriptive statistics for TRUE total TPH, A085 (bug-flagged), TPH bands, BTEX
  checks/tph_top10.csv             top 10 Phase 1 samples by TRUE EC5-EC44 total TPH vs buggy A085
  checks/asbestos_summary.csv      asbestos screen and quantification bands (>0.001 / >0.01 / >0.1%)
  checks/standards_check_log.txt   run log, SOM caveat, and A085 audit verification

Run
  C:/Users/jiang/AppData/Local/Python/pythoncore-3.14-64/python.exe -I scripts/08_compare_standards.py
  (standard library only; any Python 3.10+ works)
"""
import csv
import math
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

DATA = config.DATA
CHECKS = config.CHECKS


def read_csv(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(s):
    """Parse a number; return None for blank, '-', 'nan', or non-numeric text."""
    if s is None:
        return None
    t = str(s).strip().replace(",", "")
    if t in ("", "-", "nan", "None"):
        return None
    if t.startswith("<"):
        t = t[1:].strip()
    try:
        return float(t)
    except ValueError:
        return None


def q(sorted_vals, p):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return sorted_vals[int(k)]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def fmt(v, nd=4):
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.{nd}f}".rstrip("0").rstrip(".")
    return str(v)


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------
# C4SL lookup (all 18 used=yes values: 6 substances x commercial/POSresi/POSpark)
# ---------------------------------------------------------------------------
C4SL = {}
for r in read_csv("c4sl_values.csv"):
    if r["used_in_exceedance_count"] != "yes":
        continue
    C4SL[(r["substance"], r["land_use"])] = float(r["value"])

SUBSTANCES = [
    # (label, phase 1 det_id, phase 2 phase1_equivalent, C4SL substance)
    ("Arsenic", "A038",
     "Heavy Metals / Metalloids|Arsenic (aqua regia extractable)", "Arsenic"),
    ("Lead", "A045",
     "Heavy Metals / Metalloids|Lead (aqua regia extractable)", "Lead"),
    ("Cadmium", "A041",
     "Heavy Metals / Metalloids|Cadmium (aqua regia extractable)", "Cadmium"),
    ("Benzo(a)pyrene", "A030",
     "Speciated PAHs|Benzo(a)pyrene", "Benzo(a)pyrene"),
    ("Chromium VI", "A042",
     "Heavy Metals / Metalloids|Chromium (hexavalent)", "Chromium VI"),
    ("Benzene", "A052",
     "Monoaromatics & Oxygenates|Benzene", "Benzene"),
    ("Total Cyanide", "A010",
     "General Inorganics|Total Cyanide", None),
]

p1 = read_csv("phase1_soil_long.csv")
s1 = {r["sample_col_index"]: r for r in read_csv("phase1_samples.csv")}
d1 = {r["det_id"]: r for r in read_csv("phase1_determinands.csv")}
p2 = read_csv("phase2_soil_long.csv")
s2 = {r["sample_ref"]: r for r in read_csv("phase2_samples.csv")}

# result index: (phase, substance) -> list of dicts
results = defaultdict(list)
for label, det_id, _p2name, _c4 in SUBSTANCES:
    det = d1[det_id]
    gac = num(det["gac"])
    for r in p1:
        if r["det_id"] != det_id:
            continue
        v = num(r["value_num"])
        if v is None:
            continue
        s = s1[r["sample_col_index"]]
        results[("P1", label)].append({
            "phase": "P1", "substance": label, "sample": r["sample_col_index"],
            "hole": r["hole_id"], "depth": r["depth_m"], "strata": s["strata"],
            "value_raw": r["value_raw"], "value": v, "below_lod": r["below_lod"],
            "unit": r["unit"], "gac": gac, "page": r["source_page"],
        })

for label, det_id, p2name, _c4 in SUBSTANCES:
    if not p2name:
        continue
    gac = num(d1[det_id]["gac"])
    for r in p2:
        if r["phase1_equivalent"] != p2name:
            continue
        v = num(r["value_num"])
        if v is None:
            continue
        results[("P2", label)].append({
            "phase": "P2", "substance": label, "sample": r["sample_ref"],
            "hole": r["hole_id"], "depth": r["depth_m"], "strata": "",
            "value_raw": r["value_raw"], "value": v, "below_lod": r["below_lod"],
            "unit": r["unit"], "gac": gac, "page": r["report_page"],
        })

# ---------------------------------------------------------------------------
# sample-level output, exceedance_holes, and summary
# ---------------------------------------------------------------------------
sample_rows = []
exceedance_holes = []
summary = []

C4SL_SUBSTANCE = {lab: c4sub for lab, _d, _p, c4sub in SUBSTANCES}

for (phase, label), rows in sorted(results.items()):
    c4 = C4SL_SUBSTANCE[label]
    c4_comm = C4SL.get((c4, "commercial")) if c4 else None
    pos1 = C4SL.get((c4, "POSresi")) if c4 else None
    pos2 = C4SL.get((c4, "POSpark")) if c4 else None
    for r in rows:
        detected = (r["below_lod"] == "0")
        ge_gac = detected and r["gac"] is not None and r["value"] >= r["gac"]
        gt_gac = detected and r["gac"] is not None and r["value"] > r["gac"]
        ge_c4c = detected and c4_comm is not None and r["value"] >= c4_comm
        gt_c4c = detected and c4_comm is not None and r["value"] > c4_comm
        ge1 = detected and pos1 is not None and r["value"] >= pos1
        gt1 = detected and pos1 is not None and r["value"] > pos1
        ge2 = detected and pos2 is not None and r["value"] >= pos2
        gt2 = detected and pos2 is not None and r["value"] > pos2
        srow = {
            **r,
            "c4sl_comm": c4_comm, "c4sl_pos1": pos1, "c4sl_pos2": pos2,
            "ge_gac": int(ge_gac), "gt_gac": int(gt_gac),
            "ge_c4sl_comm": int(ge_c4c), "gt_c4sl_comm": int(gt_c4c),
            "ge_pos1": int(ge1), "gt_pos1": int(gt1),
            "ge_pos2": int(ge2), "gt_pos2": int(gt2),
        }
        sample_rows.append(srow)
        flags_ge = []
        flags_gt = []
        for tag, fg, ft in (("GAC_comm", ge_gac, gt_gac),
                            ("C4SL_comm", ge_c4c, gt_c4c),
                            ("C4SL_POS2_park", ge2, gt2),
                            ("C4SL_POS1_resi", ge1, gt1)):
            if fg:
                flags_ge.append(tag)
            if ft:
                flags_gt.append(tag)
        if flags_ge:
            exceedance_holes.append({
                "phase": r["phase"], "hole_id": r["hole"], "sample": r["sample"],
                "depth_m": r["depth"], "strata": r["strata"],
                "determinand": label, "value_raw": r["value_raw"],
                "value_num": fmt(r["value"]), "unit": r["unit"],
                "exceeded_ge": ";".join(flags_ge),
                "exceeded_gt": ";".join(flags_gt),
                "boundary_equal": "yes" if flags_ge != flags_gt else "no",
                "page": r["page"],
            })

    for subset in (["all"] if phase == "P2" else ["all", "MG"]):
        sub = rows if subset == "all" else [r for r in rows if r["strata"] == "MG"]
        if not sub:
            continue
        tested = len(sub)
        detected = [r for r in sub if r["below_lod"] == "0"]
        vmax = max(detected, key=lambda r: r["value"]) if detected else None
        for std_name, threshold in (
            ("GAC commercial (Arup)", sub[0]["gac"] if sub else None),
            ("C4SL Commercial", c4_comm),
            ("C4SL Public Open Space 1 (POSresi)", pos1),
            ("C4SL Public Open Space 2 (POSpark)", pos2),
        ):
            if threshold is None:
                continue
            ge_rows = [r for r in detected if r["value"] >= threshold]
            gt_rows = [r for r in detected if r["value"] > threshold]
            summary.append({
                "phase": phase, "substance": label, "subset": subset,
                "standard": std_name, "threshold_mg_per_kg": fmt(threshold),
                "n_tested": tested, "n_detected": len(detected),
                "n_below_lod": tested - len(detected),
                "n_ge": len(ge_rows), "n_gt": len(gt_rows),
                "n_holes_ge": len({r["hole"] for r in ge_rows}),
                "n_holes_gt": len({r["hole"] for r in gt_rows}),
                "pct_ge_of_tested": fmt(100.0 * len(ge_rows) / tested, 1) if tested else "",
                "max_value": fmt(vmax["value"]) if vmax else "",
                "max_sample": (f"{vmax['hole']} {vmax['depth']} m" if vmax else ""),
                "max_page": vmax["page"] if vmax else "",
            })

# ---------------------------------------------------------------------------
# TPH + BTEX summary (including TRUE EC5-EC44 total vs buggy A085)
# ---------------------------------------------------------------------------
by_sample_det = {}
for r in p1:
    by_sample_det[(r["sample_col_index"], r["det_id"])] = r

# Compute TRUE total TPH (EC5-EC44) = A073 (Aliphatic EC5-EC44) + A084 (Aromatic EC5-EC44)
# Only sum detected values; if both A073 and A084 are below_lod (<10), mark as below_lod.
true_tph_records = []
triple_check_matches = 0
triple_check_tested = 0
indiv_bands = [f"A{i:03d}" for i in (63, 64, 65, 66, 67, 68, 69, 71, 72, 73,
                                     74, 75, 76, 77, 78, 79, 80, 82, 83, 84)]
for col_idx, sinfo in sorted(s1.items(), key=lambda kv: int(kv[0])):
    r73 = by_sample_det.get((col_idx, "A073"))
    r84 = by_sample_det.get((col_idx, "A084"))
    r85 = by_sample_det.get((col_idx, "A085"))
    if not r73 or not r84:
        continue
    v73 = num(r73["value_num"]) if r73["below_lod"] == "0" else 0.0
    v84 = num(r84["value_num"]) if r84["below_lod"] == "0" else 0.0
    det_flag = (r73["below_lod"] == "0") or (r84["below_lod"] == "0")
    tot = (v73 or 0.0) + (v84 or 0.0)
    a85_v = num(r85["value_num"]) if (r85 and r85["below_lod"] == "0") else None
    if det_flag and a85_v is not None:
        # Check whether A085 equals sum of all detected rows A063..A084 (triple-count bug)
        s_all = 0.0
        for did in indiv_bands:
            rr = by_sample_det.get((col_idx, did))
            if rr and rr["below_lod"] == "0" and num(rr["value_num"]) is not None:
                s_all += num(rr["value_num"])
        triple_check_tested += 1
        if abs(s_all - a85_v) <= max(1.0, 0.01 * a85_v):
            triple_check_matches += 1
    true_tph_records.append({
        "sample": col_idx, "hole_id": sinfo["hole_id"], "depth_m": sinfo["depth_m"],
        "strata": sinfo["strata"], "detected": det_flag,
        "a073_aliph_ec5_44": v73 if r73["below_lod"] == "0" else None,
        "a084_arom_ec5_44": v84 if r84["below_lod"] == "0" else None,
        "true_total_ec5_44": tot if det_flag else None,
        "a085_buggy_printed": a85_v,
        "a085_to_true_ratio": round(a85_v / tot, 2) if (det_flag and tot > 0 and a85_v is not None) else "",
        "page": r73["source_page"],
    })

tph = []
det_true = [r for r in true_tph_records if r["detected"]]
vals_true = sorted(r["true_total_ec5_44"] for r in det_true)
top_true = max(det_true, key=lambda r: r["true_total_ec5_44"])
tph.append({
    "phase": "P1", "det_id": "CALC_TPH_EC5_EC44",
    "determinand": "Calculated Total TPH (A073 Aliphatic EC5-EC44 + A084 Aromatic EC5-EC44)",
    "unit": "mg/kg", "n_tested": len(true_tph_records), "n_detected": len(det_true),
    "n_below_lod": len(true_tph_records) - len(det_true),
    "min_detected": fmt(vals_true[0]), "median_detected": fmt(q(vals_true, 0.5)),
    "p90_detected": fmt(q(vals_true, 0.90)), "p95_detected": fmt(q(vals_true, 0.95)),
    "max_detected": fmt(vals_true[-1]), "gac": "", "n_ge_gac": "",
    "max_sample": f"{top_true['hole_id']} {top_true['depth_m']} m",
    "audit_note": "Recommended total TPH (sum of detected A073 + A084); avoids A085 triple-count bug.",
})

tph_ids = (["A085"] + [f"A{i:03d}" for i in range(63, 85) if i not in (70, 81)]
           + ["A070", "A081", "A052", "A053", "A054", "A055", "A056"])
for det_id in tph_ids:
    det = d1.get(det_id)
    if not det:
        continue
    rows = [r for r in p1 if r["det_id"] == det_id]
    if not rows:
        continue
    tested = len(rows)
    detected = [r for r in rows if r["below_lod"] == "0" and num(r["value_num"]) is not None]
    vals = sorted(num(r["value_num"]) for r in detected)
    gac = num(det["gac"])
    note = ""
    if det_id == "A085":
        note = (f"SOURCE TABLE BUG: sums individual bands + EC5-EC35 + EC5-EC44 (~3x inflated; "
                f"verified on {triple_check_matches}/{triple_check_tested} detected samples). Do NOT cite as total TPH.")
    elif det_id in ("A070", "A081"):
        note = "Only 5 samples tested; no numeric GAC printed."
    tph.append({
        "phase": "P1", "det_id": det_id, "determinand": det["determinand"],
        "unit": det["unit"], "n_tested": tested, "n_detected": len(detected),
        "n_below_lod": tested - len(detected),
        "min_detected": fmt(vals[0]) if vals else "",
        "median_detected": fmt(q(vals, 0.5)) if vals else "",
        "p90_detected": fmt(q(vals, 0.90)) if vals else "",
        "p95_detected": fmt(q(vals, 0.95)) if vals else "",
        "max_detected": fmt(vals[-1]) if vals else "",
        "gac": fmt(gac) if gac is not None else "",
        "n_ge_gac": sum(1 for r in detected if gac is not None and num(r["value_num"]) >= gac) if gac is not None else "",
        "max_sample": (f"{max(detected, key=lambda r: num(r['value_num']))['hole_id']} "
                       f"{max(detected, key=lambda r: num(r['value_num']))['depth_m']} m" if detected else ""),
        "audit_note": note,
    })

# Phase 2 total TPH + BTEX
for p2eq, det_tag, det_label in (
    ("Petroleum Hydrocarbons|Total TPH - Aliphatic and Aromatic", "P2_TPH_total", "TPH (C6 to C40) petroleum group"),
    ("Monoaromatics & Oxygenates|Benzene", "P2_Benzene", "Benzene"),
    ("Monoaromatics & Oxygenates|Toluene", "P2_Toluene", "Toluene"),
    ("Monoaromatics & Oxygenates|Ethylbenzene", "P2_Ethylbenzene", "Ethylbenzene"),
    ("Monoaromatics & Oxygenates|p & m-xylene", "P2_Xylene", "Xylene (total)"),
):
    p2t = [r for r in p2 if r["phase1_equivalent"] == p2eq]
    if not p2t:
        continue
    detected = [r for r in p2t if r["below_lod"] == "0" and num(r["value_num"]) is not None]
    vals = sorted(num(r["value_num"]) for r in detected)
    tph.append({
        "phase": "P2", "det_id": det_tag, "determinand": det_label,
        "unit": "mg/kg", "n_tested": len(p2t), "n_detected": len(detected),
        "n_below_lod": len(p2t) - len(detected),
        "min_detected": fmt(vals[0]) if vals else "",
        "median_detected": fmt(q(vals, 0.5)) if vals else "",
        "p90_detected": fmt(q(vals, 0.90)) if vals else "",
        "p95_detected": fmt(q(vals, 0.95)) if vals else "",
        "max_detected": fmt(vals[-1]) if vals else "",
        "gac": "", "n_ge_gac": "",
        "max_sample": (f"{max(detected, key=lambda r: num(r['value_num']))['hole_id']} "
                       f"{max(detected, key=lambda r: num(r['value_num']))['depth_m']} m" if detected else ""),
        "audit_note": "From Phase 2 HazWasteOnline single-total entry (not triple-counted)." if det_tag == "P2_TPH_total" else "",
    })

# Top 10 Phase 1 samples by TRUE total TPH (EC5-EC44)
top10_rows = sorted(det_true, key=lambda r: r["true_total_ec5_44"], reverse=True)[:10]
for rank, r in enumerate(top10_rows, 1):
    r["rank"] = rank

# ---------------------------------------------------------------------------
# asbestos summary (below_lod excluded from min/max; bands >0.001 / >0.01 / >0.1%)
# ---------------------------------------------------------------------------
asb = []
for det_id in ("A004", "A005", "A006", "A007"):
    det = d1[det_id]
    rows = [r for r in p1 if r["det_id"] == det_id]
    if not rows:
        continue
    strata_c = Counter(s1[r["sample_col_index"]]["strata"] for r in rows)
    strata_str = "; ".join(f"{k}={v}" for k, v in sorted(strata_c.items()))
    if det_id == "A005":
        c = Counter(r["value_raw"] for r in rows)
        asb.append({
            "det_id": det_id, "determinand": det["determinand"], "unit": det["unit"],
            "n_tested": len(rows), "n_detected": c.get("Detected", 0),
            "n_not_detected": c.get("Not-detected", 0),
            "pct_detected": fmt(100.0 * c.get("Detected", 0) / len(rows), 1),
            "min_detected": "", "max_detected": "",
            "n_gt_0_001": "", "n_ge_0_001": "", "n_gt_0_01": "", "n_gt_0_1": "",
            "strata_breakdown": strata_str,
            "values": "; ".join(f"{k}={v}" for k, v in sorted(c.items())),
        })
    elif det_id in ("A006", "A007"):
        det_rows = [r for r in rows if r["below_lod"] == "0" and num(r["value_num"]) is not None]
        bl_rows = [r for r in rows if r["below_lod"] == "1"]
        vals = [num(r["value_num"]) for r in det_rows]
        asb.append({
            "det_id": det_id, "determinand": det["determinand"], "unit": det["unit"],
            "n_tested": len(rows), "n_detected": len(det_rows),
            "n_not_detected": len(bl_rows),
            "pct_detected": fmt(100.0 * len(det_rows) / len(rows), 1),
            "min_detected": fmt(min(vals)) if vals else "",
            "max_detected": fmt(max(vals)) if vals else "",
            "n_gt_0_001": sum(1 for v in vals if v > 0.001),
            "n_ge_0_001": sum(1 for v in vals if v >= 0.001),
            "n_gt_0_01": sum(1 for v in vals if v > 0.01),
            "n_gt_0_1": sum(1 for v in vals if v > 0.1),
            "strata_breakdown": strata_str,
            "values": f"detected={len(det_rows)}; below_lod(<0.001)={len(bl_rows)}; >0.001%={sum(1 for v in vals if v > 0.001)}; >0.01%={sum(1 for v in vals if v > 0.01)}; >0.1%={sum(1 for v in vals if v > 0.1)}",
        })
    else:
        c = Counter(r["value_raw"] for r in rows)
        asb.append({
            "det_id": det_id, "determinand": det["determinand"], "unit": det["unit"],
            "n_tested": len(rows), "n_detected": len(rows),
            "n_not_detected": 0, "pct_detected": "100",
            "min_detected": "", "max_detected": "",
            "n_gt_0_001": "", "n_ge_0_001": "", "n_gt_0_01": "", "n_gt_0_1": "",
            "strata_breakdown": strata_str,
            "values": "; ".join(f"{k}={v}" for k, v in sorted(c.items())),
        })

# ---------------------------------------------------------------------------
# write outputs
# ---------------------------------------------------------------------------
sample_fields = ["phase", "substance", "sample", "hole", "depth", "strata",
                 "value_raw", "value", "below_lod", "unit", "gac",
                 "c4sl_comm", "c4sl_pos1", "c4sl_pos2",
                 "ge_gac", "gt_gac", "ge_c4sl_comm", "gt_c4sl_comm",
                 "ge_pos1", "gt_pos1", "ge_pos2", "gt_pos2", "page"]
write_csv(DATA / "c4sl_sample_level.csv", sample_rows, sample_fields)
write_csv(DATA / "exceedance_holes.csv", exceedance_holes,
          ["phase", "hole_id", "sample", "depth_m", "strata", "determinand",
           "value_raw", "value_num", "unit", "exceeded_ge", "exceeded_gt",
           "boundary_equal", "page"])
write_csv(CHECKS / "exceedance_summary.csv", summary,
          ["phase", "substance", "subset", "standard", "threshold_mg_per_kg",
           "n_tested", "n_detected", "n_below_lod", "n_ge", "n_gt",
           "n_holes_ge", "n_holes_gt", "pct_ge_of_tested",
           "max_value", "max_sample", "max_page"])
write_csv(CHECKS / "tph_summary.csv", tph,
          ["phase", "det_id", "determinand", "unit", "n_tested", "n_detected",
           "n_below_lod", "min_detected", "median_detected", "p90_detected",
           "p95_detected", "max_detected", "gac", "n_ge_gac", "max_sample", "audit_note"])
write_csv(CHECKS / "tph_top10.csv", top10_rows,
          ["rank", "hole_id", "depth_m", "strata", "a073_aliph_ec5_44",
           "a084_arom_ec5_44", "true_total_ec5_44", "a085_buggy_printed",
           "a085_to_true_ratio", "page"])
write_csv(CHECKS / "asbestos_summary.csv", asb,
          ["det_id", "determinand", "unit", "n_tested", "n_detected", "n_not_detected",
           "pct_detected", "min_detected", "max_detected",
           "n_gt_0_001", "n_ge_0_001", "n_gt_0_01", "n_gt_0_1",
           "strata_breakdown", "values"])

with open(CHECKS / "standards_check_log.txt", "w", encoding="utf-8") as f:
    f.write("C4SL values used (England Policy Companion Document p.13, final C4SLs; all 18 compared)\n")
    for k in sorted(C4SL):
        f.write(f"  {k[0]:18s} {k[1]:12s} {C4SL[k]}\n")
    f.write("\nSOM caveat:\n")
    f.write("  C4SL values assume sandy loam with 6% SOM (Policy Companion p.13 note 9).\n")
    f.write("  Arup commercial GACs were derived using CLEA 1.07 at 1% SOM (Seg001 p.38).\n")
    f.write("  For organic substances (Benzo(a)pyrene, Benzene), 6% SOM C4SLs are less stringent than 1% SOM equivalents.\n")
    f.write("\nA085 source-table bug verification:\n")
    f.write(f"  A085 == sum(A063..A084 incl. subtotals) within 1%: {triple_check_matches}/{triple_check_tested} detected samples.\n")
    f.write(f"  TRUE Total TPH (A073+A084) max: {fmt(vals_true[-1])} mg/kg at {top_true['hole_id']} {top_true['depth_m']} m (A085 prints {fmt(top_true['a085_buggy_printed'])}).\n")
    f.write("\nResults by phase/substance:\n")
    for k in sorted(results):
        f.write(f"  {k}: {len(results[k])} numeric results\n")
    f.write("\nAsbestos:\n")
    for r in asb:
        f.write(f"  {r['det_id']} n={r['n_tested']} det={r['n_detected']} strata=({r['strata_breakdown']}) {r['values']}\n")

print("C4SL lookup:", len(C4SL), "values (all 18 compared)")
print("sample-level rows:", len(sample_rows))
print("exceedance_holes rows:", len(exceedance_holes))
print("summary rows:", len(summary))
print("TPH+BTEX rows:", len(tph))
print(f"A085 triple-count bug verified: {triple_check_matches}/{triple_check_tested} detected samples")
print(f"TRUE Total TPH (A073+A084) max: {fmt(vals_true[-1])} mg/kg ({top_true['hole_id']} {top_true['depth_m']} m)")
print("asbestos A006/A007:", asb[2]["values"])
