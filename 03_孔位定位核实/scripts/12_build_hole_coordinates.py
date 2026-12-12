"""Build the Phase 1 hole-coordinate table from the Route D vector symbols and
the transcribed Drawing 4 labels, with independent raster (Route C), contour
(Route A), and groundwater-plan (Route B) cross-checks attached.

Special cases
  - BH036A has no vector symbol of its own. It is placed at V085 (BH036,
    E=549068.885, N=182183.192), as shown on Drawings 6-7 (arsenic and lead
    concentration plans) and stated in Seg001 p.40 ("BH036 and BH036A... this
    location"); working uncertainty tier 3.0 m for the ~2-3 m re-drill offset.
  - BH053: V015 is a separate vector symbol (Lambeth Group borehole) at the
    same page coordinates as V016 (TP006), hidden under TP006 in the raster.
  - TP059-TP065 are trial trenches; sub-IDs such as TP062(1)/(2) are sampling
    points along one trench and take the trench symbol.
  - Working uncertainty tiers: 0.5 m (Route D confirmed by Route C, p95=0.42 m);
    1.0 m (Route D only / co-located / TP011A 0.5 m ambiguity); 3.0 m (BH036A).

Outputs
  data/recovered_hole_coordinates.csv   one row per Phase 1 hole ID (122)
  data/phase2_hole_coordinates.csv      the 22 Phase 2 Table 1 surveyed coordinates
  data/holes_master.csv                 Phase 1 + Phase 2 (144 rows)
  checks/coordinate_audit.csv           audit columns and cross-check distances
  checks/coordinate_summary.txt         counts and accuracy summary

Run
  C:/Users/jiang/AppData/Local/Python/pythoncore-3.14-64/python.exe -I scripts/12_build_hole_coordinates.py
  (standard library only; any Python 3.10+ works)
"""
import csv
import os
import re
import statistics
import sys
from collections import Counter, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data")
CHECKS = os.path.join(ROOT, "checks")

# Phase 1 path is a sibling folder; BASE is ...\10_261116_CDRF2027投稿准备
P1 = os.path.join(BASE, "02_实测数据提取", "data")


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def fnum(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# inputs
# ---------------------------------------------------------------------------
samples = read_csv(os.path.join(P1, "phase1_samples.csv"))
labels = read_csv(os.path.join(ROOT, "data_input", "label_transcription_drawing4.csv"))
route_d = {r["sym_id"]: r for r in read_csv(os.path.join(ROOT, "work", "routeD_symbols.csv"))}
route_c = {r["sym_id"]: r for r in read_csv(os.path.join(ROOT, "checks", "routeC_d04_vs_routeD.csv"))}
route_a = {r["hole_id"]: r for r in read_csv(os.path.join(ROOT, "checks", "routeA_per_hole.csv"))}
route_b = read_csv(os.path.join(ROOT, "checks", "routeB_symbols_vs_routeD.csv"))
phase2 = read_csv(os.path.join(P1, "phase2_holes.csv"))
phase2_samples = read_csv(os.path.join(P1, "phase2_samples.csv"))

# label -> sym_id; TP011 / TP011A are the only duplicate labels
label_to_sym = {}
for r in labels:
    for lab in str(r["label_read"]).split("|"):
        label_to_sym.setdefault(lab.strip(), []).append(r["sym_id"])

# route B: median distance per hole
rb = {}
for r in route_b:
    rb.setdefault(r["hole_id"], []).append(float(r["d_m"]))
rb = {k: statistics.median(v) for k, v in rb.items()}

# Phase 1 samples grouped by hole
by_hole = OrderedDict()
for r in samples:
    by_hole.setdefault(r["hole_id"], []).append(r)

# Phase 2 groups
p2_by_hole = {}
for r in phase2_samples:
    p2_by_hole.setdefault(r["hole_id"], []).append(r)

# ---------------------------------------------------------------------------
# Phase 1 rows
# ---------------------------------------------------------------------------
p1_rows = []
audit = []
for hole in sorted(by_hole):
    recs = by_hole[hole]
    base = re.sub(r"\(\d+\)$", "", hole)
    is_trench_sub = (base != hole)
    note = []
    if base == "BH036A":
        # Verified on Drawings 6 & 7 (Arsenic & Lead plans) and Seg001 p.40:
        # BH036A is an adjacent re-drill of BH036 (V085), ~2-3 m offset,
        # NOT at TP044 (V086, which is 20.8 m west and clean).
        sym = "V085"
        note.append("re-drill adjacent to BH036 (V085, ~2-3 m offset on Drawings 6-7; "
                    "no separate vector symbol on AGI p6); previously misassigned to TP044 (V086) and corrected 2026-12-03")
        quality = "adjacent_redrill"
    elif base == "TP011A":
        sym = "V021"
        note.append("two trial-pit symbols (V020/V021) 0.5 m apart carry TP011 and TP011A; "
                    "which is which cannot be read from the drawing; TP011 is not in the Phase 1 table")
        quality = "ambiguous"
    elif base in label_to_sym:
        syms = label_to_sym[base]
        sym = syms[0]
        if base == "BH053":
            note.append("separate vector symbol V015 (Lambeth Group) at identical page coordinates to V016 (TP006); "
                        "hidden beneath TP006 in Drawing 4 raster")
            quality = "colocated_vector"
        elif base == "BH008":
            note.append("V013 (BH008); label sits upper-right of symbol (BH053 is V015 to the southwest)")
            quality = "normal"
        else:
            quality = "normal"
    else:
        sym = ""
        quality = "fallback"
        note.append("no Route D symbol label; coordinate from fallback")

    if is_trench_sub:
        note.append(f"trial-trench sub-location {hole}; mapped to single trench symbol centre ({base})")

    if sym and sym in route_d:
        d = route_d[sym]
        east, north = float(d["easting"]), float(d["northing"])
        if quality == "adjacent_redrill":
            source = "routeD_vec_adjacent_redrill"
        elif quality == "colocated_vector":
            source = "routeD_vec_colocated"
        elif quality == "ambiguous":
            source = "routeD_vec_ambiguous"
        else:
            source = "routeD_vec"
        rc = route_c.get(sym)
        rc_d = float(rc["d_m"]) if rc else None
        if quality == "adjacent_redrill":
            sigma = 3.0
        elif quality in ("colocated_vector", "ambiguous"):
            sigma = 1.0
        elif rc_d is None:
            sigma = 1.0
            note.append("vector symbol not detected in Drawing 4 raster; cross-checked via Route A/B where available")
        else:
            sigma = 0.5
    else:
        if base in rb:
            east = north = ""
            source = "routeB_only"
            sigma = 1.5
            note.append("only a Route B distance is available; coordinate not filled")
        elif base in route_a:
            east, north = float(route_a[base]["easting_A"]), float(route_a[base]["northing_A"])
            source = "routeA_contour"
            sigma = 2.0
            note.append("coordinate from contour-plot registration (Route A)")
        else:
            east = north = ""
            source = "missing"
            sigma = ""
            note.append("no coordinate recovered")
        sym = ""
        rc_d = None

    strata = sorted({r["strata"] for r in recs})
    depths = sorted(fnum(r["depth_m"]) for r in recs if fnum(r["depth_m"]) is not None)
    ra = route_a.get(base) or route_a.get(base + "D")
    ra_d = float(ra["d_A_D_m"]) if ra else None

    row = {
        "hole_id": hole,
        "hole_id_base": base,
        "n_samples": len(recs),
        "strata": ";".join(strata),
        "depth_min_m": depths[0] if depths else "",
        "depth_max_m": depths[-1] if depths else "",
        "sym_id": sym,
        "drawing_label": base,
        "easting": east,
        "northing": north,
        "coord_source": source,
        "coord_sigma_m": sigma,
        "raster_check": "yes" if rc_d is not None else "no",
        "routeC_d_m": round(rc_d, 3) if rc_d is not None else "",
        "routeA_d_m": round(ra_d, 3) if ra_d is not None else "",
        "routeB_d_m": round(rb[base], 3) if base in rb else "",
        "coord_note": "; ".join(note),
    }
    p1_rows.append(row)
    audit.append(row)

# ---------------------------------------------------------------------------
# Phase 2 rows
# ---------------------------------------------------------------------------
p2_rows = []
for r in phase2:
    e, n = fnum(r["easting"]), fnum(r["northing"])
    if e is None or n is None:
        continue
    recs = p2_by_hole.get(r["hole_id"], [])
    depths = sorted(fnum(x["depth_m"]) for x in recs if fnum(x["depth_m"]) is not None)
    p2_rows.append({
        "hole_id": r["hole_id"], "easting": e, "northing": n,
        "n_samples": len(recs), "sample_depths_m": r["sample_depths_m"],
        "depth_min_m": depths[0] if depths else "", "depth_max_m": depths[-1] if depths else "",
        "coord_source": "phase2_table1_survey",
        "coord_sigma_m": 0.1,
        "coord_note": "Delta-Simons Table 1 surveyed coordinate (Phase2_GCRA_p0001-0100.pdf pp.62-64)",
        "source_page": r["source_page"], "table1_row_text": r["table1_row_text"],
    })

# combined master
master = []
for r in p1_rows:
    master.append({
        "phase": "P1", "hole_id": r["hole_id"], "easting": r["easting"], "northing": r["northing"],
        "n_samples": r["n_samples"], "strata": r["strata"],
        "depth_min_m": r["depth_min_m"], "depth_max_m": r["depth_max_m"],
        "coord_source": r["coord_source"], "coord_sigma_m": r["coord_sigma_m"],
        "notes": r["coord_note"],
    })
for r in p2_rows:
    master.append({
        "phase": "P2", "hole_id": r["hole_id"], "easting": r["easting"], "northing": r["northing"],
        "n_samples": r["n_samples"], "strata": "",
        "depth_min_m": r["depth_min_m"], "depth_max_m": r["depth_max_m"],
        "coord_source": r["coord_source"], "coord_sigma_m": r["coord_sigma_m"],
        "notes": r["coord_note"],
    })

# ---------------------------------------------------------------------------
# write
# ---------------------------------------------------------------------------
p1_fields = ["hole_id", "hole_id_base", "n_samples", "strata", "depth_min_m", "depth_max_m",
             "sym_id", "drawing_label", "easting", "northing", "coord_source", "coord_sigma_m",
             "raster_check", "routeC_d_m", "routeA_d_m", "routeB_d_m", "coord_note"]
p2_fields = ["hole_id", "easting", "northing", "n_samples", "sample_depths_m",
             "depth_min_m", "depth_max_m", "coord_source", "coord_sigma_m",
             "coord_note", "source_page", "table1_row_text"]
master_fields = ["phase", "hole_id", "easting", "northing", "n_samples", "strata",
                 "depth_min_m", "depth_max_m", "coord_source", "coord_sigma_m", "notes"]

write_csv(os.path.join(DATA, "recovered_hole_coordinates.csv"), p1_rows, p1_fields)
write_csv(os.path.join(DATA, "phase2_hole_coordinates.csv"), p2_rows, p2_fields)
write_csv(os.path.join(DATA, "holes_master.csv"), master, master_fields)
write_csv(os.path.join(CHECKS, "coordinate_audit.csv"), audit, p1_fields)

missing = [r for r in p1_rows if r["easting"] == ""]
q = Counter(r["coord_source"] for r in p1_rows)
sigmas = [r["coord_sigma_m"] for r in p1_rows if isinstance(r["coord_sigma_m"], float)]
rc = [r["routeC_d_m"] for r in p1_rows if r["routeC_d_m"] != ""]
ra = [r["routeA_d_m"] for r in p1_rows if r["routeA_d_m"] != ""]
rbv = [r["routeB_d_m"] for r in p1_rows if r["routeB_d_m"] != ""]

with open(os.path.join(CHECKS, "coordinate_summary.txt"), "w", encoding="utf-8") as f:
    f.write(f"Phase 1 hole IDs: {len(p1_rows)}\n")
    f.write(f"with coordinates: {len(p1_rows) - len(missing)}\n")
    f.write(f"without coordinates: {len(missing)} {[r['hole_id'] for r in missing]}\n")
    f.write(f"coord_source counts: {dict(q)}\n")
    f.write(f"working uncertainty tiers (m): {sorted(set(sigmas))}\n")
    if rc:
        f.write(f"Route C agreement: n={len(rc)} median={statistics.median(rc):.3f} m "
                f"max={max(rc):.3f} m\n")
    if ra:
        f.write(f"Route A agreement: n={len(ra)} median={statistics.median(ra):.3f} m "
                f"max={max(ra):.3f} m\n")
    if rbv:
        f.write(f"Route B agreement: n={len(rbv)} median={statistics.median(rbv):.3f} m "
                f"max={max(rbv):.3f} m\n")
    f.write(f"Phase 2 holes with coordinates: {len(p2_rows)}\n")
    f.write(f"master rows: {len(master)}\n")

print(open(os.path.join(CHECKS, "coordinate_summary.txt"), encoding="utf-8").read())
