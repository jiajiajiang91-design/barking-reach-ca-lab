"""Built-in checksum of the Phase 1 parse.

For every determinand row of the Arup table, recompute from data/phase1_soil_long.csv
  n tested, n above LOD, n above the printed GAC, min, max
and compare with the figures printed in the table's own left-hand columns
(">LOD", ">Criteria", "Min.", "Max."), as parsed into data/phase1_determinands.csv.

Rules (stated so the comparison can be re-derived):
  n tested      = number of sample cells with a result (anything except '-' or blank)
  n above LOD   = results without a '<' sign that parse as a number
  n above GAC   = results without '<' with value > GAC (strict)
  min printed '< x'  -> matches if at least one parsed result is '< x'
  min printed number -> matches if it equals the smallest parsed value, counting a '<x' result as x
  max printed number -> matches if it equals the largest parsed detected value
  max printed '< x'  -> matches if no result is detected and at least one parsed result is '< x'
Mismatches are then tested against three data-derived explanations (column 'explanation'):
  E1 raised-LOD results counted as detections by the source spreadsheet:
     printed n above LOD = parsed detections + number of '<' results whose limit differs from
     the row's most frequent '<' limit
  E2 a result equal to the GAC counted as an exceedance by the source spreadsheet:
     printed n above GAC = number of parsed results >= GAC
  E3 the printed statistics contradict each other: printed min is '< x' (so at least one result
     is below LOD) while printed n above LOD equals n tested
Anything not covered by E1-E3 is left as 'unexplained'.
Output: checks/phase1_checksum.csv, checks/phase1_checksum_summary.txt
Usage : python.exe -I 02_checksum_phase1.py
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

RE_OUTOF = re.compile(r"^(\d+) out of (\d+)$")
RE_LT_ALL = re.compile(r"<\s*([0-9.]+)")


def fnum(s):
    try:
        return float(s)
    except ValueError:
        return None


def eq(a, b):
    return a is not None and b is not None and abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def main():
    dets = list(csv.DictReader(open(config.DATA / "phase1_determinands.csv", encoding="utf-8")))
    vals = defaultdict(list)
    for r in csv.DictReader(open(config.DATA / "phase1_soil_long.csv", encoding="utf-8")):
        vals[r["det_id"]].append(r)

    out = []
    counts = defaultdict(int)
    for d in dets:
        if d["row_type"] == "heading":
            continue
        rows = vals.get(d["det_id"], [])
        n_tested = len(rows)
        det_vals = [float(r["value_num"]) for r in rows if r["below_lod"] == "0"]
        lt_vals = [float(r["value_num"]) for r in rows if r["below_lod"] == "1"]
        n_text = sum(1 for r in rows if r["value_num"] == "")
        gac = fnum(d["gac"])
        n_gt_gac = sum(1 for v in det_vals if gac is not None and v > gac) if gac is not None else None
        checks = {}
        notes = []

        # n above LOD
        m = RE_OUTOF.match(d["n_above_lod_printed"])
        p_lod = p_n1 = None
        if m:
            p_lod, p_n1 = int(m.group(1)), int(m.group(2))
            checks["n_tested_vs_LOD_column"] = (p_n1 == n_tested)
            checks["n_above_lod"] = (p_lod == len(det_vals))
        # n above GAC
        m = RE_OUTOF.match(d["n_above_gac_printed"])
        p_gac = p_n2 = None
        if m:
            p_gac, p_n2 = int(m.group(1)), int(m.group(2))
            if d["unit"] == "Type":      # asbestos screen: printed figure is 'Detected' out of screened
                n_detected = sum(1 for r in rows if r["value_raw"] == "Detected")
                checks["n_tested_vs_GAC_column"] = (p_n2 == n_tested)
                checks["n_above_gac"] = (p_gac == n_detected)
                n_gt_gac = n_detected
                notes.append("asbestos screen: 'n above GAC' column holds Detected out of screened")
            else:
                checks["n_tested_vs_GAC_column"] = (p_n2 == n_tested)
                if gac is None:
                    notes.append("printed exceedance count but GAC not numeric")
                else:
                    checks["n_above_gac"] = (p_gac == n_gt_gac)
        # min
        pm = d["min_printed"]
        parsed_min = parsed_max = ""
        allv = det_vals + lt_vals
        if allv:
            lo = min(allv)
            parsed_min = ("< " if (lo in lt_vals and lo not in det_vals) else "") + f"{lo:g}"
            parsed_max = f"{max(det_vals):g}" if det_vals else "< " + f"{max(lt_vals):g}"
        if pm not in ("", "-"):
            if pm.startswith("<"):
                pl = [float(x) for x in RE_LT_ALL.findall(pm)]
                checks["min"] = bool(pl) and all(any(eq(x, v) for v in lt_vals) for x in pl)
            elif fnum(pm) is not None:
                checks["min"] = bool(allv) and eq(fnum(pm), min(allv))
            else:
                notes.append(f"min printed not numeric: {pm}")
        px = d["max_printed"]
        if px not in ("", "-"):
            if px.startswith("<"):
                pl = [float(x) for x in RE_LT_ALL.findall(px)]
                checks["max"] = (not det_vals) and bool(pl) and all(any(eq(x, v) for v in lt_vals) for x in pl)
            elif fnum(px) is not None:
                checks["max"] = bool(det_vals) and eq(fnum(px), max(det_vals))
            else:
                notes.append(f"max printed not numeric: {px}")

        if not checks:
            overall = "no_printed_statistics"
        elif all(checks.values()):
            overall = "match"
        else:
            overall = "mismatch"
        counts[overall] += 1
        failed = [k for k, v in checks.items() if not v]
        expl = []
        for k in failed:
            if k == "n_above_lod":
                common = Counter(lt_vals).most_common(1)[0][0] if lt_vals else None
                n_raised = sum(1 for v in lt_vals if v != common)
                if d["min_printed"].startswith("<") and p_lod == p_n1:
                    expl.append("E3 n_above_lod: printed min is '<' but printed n above LOD = n tested "
                                "(source table internally inconsistent)")
                elif n_raised and p_lod == len(det_vals) + n_raised:
                    expl.append(f"E1 n_above_lod: {n_raised} results reported at a raised limit "
                                f"({', '.join(sorted({'< %g' % v for v in lt_vals if v != common}))}) counted as detections in the source")
                else:
                    expl.append("unexplained n_above_lod")
            elif k == "n_above_gac":
                n_ge = sum(1 for v in det_vals if gac is not None and v >= gac)
                if p_gac == n_ge:
                    eqs = [r for r in rows if r["below_lod"] == "0" and float(r["value_num"]) == gac]
                    expl.append("E2 n_above_gac: printed count equals parsed count of results >= GAC; result(s) equal to GAC: "
                                + ", ".join(f"{r['hole_id']} {r['depth_m']} m = {r['value_raw']}" for r in eqs))
                else:
                    expl.append("unexplained n_above_gac")
            elif k == "max":
                hi = [r for r in rows if r["below_lod"] == "0" and float(r["value_num"]) == max(det_vals)] if det_vals else []
                expl.append("unexplained max: parsed maximum " + ", ".join(
                    f"{r['value_raw']} at {r['hole_id']} {r['depth_m']} m (sample col {r['sample_col_index']}, p{r['source_page']})" for r in hi)
                    + f"; printed max {px}")
            else:
                expl.append(f"unexplained {k}")
        if overall == "mismatch":
            overall = "mismatch_unexplained" if any(e.startswith("unexplained") for e in expl) else "mismatch_explained"
            counts[overall] += 1
        out.append([d["det_id"], d["group"], d["subgroup"], d["determinand"], d["unit"], d["lod"], d["gac"],
                    d["n_above_lod_printed"], f"{len(det_vals)} out of {n_tested}",
                    d["n_above_gac_printed"], ("" if n_gt_gac is None else f"{n_gt_gac} out of {n_tested}"),
                    d["min_printed"], parsed_min, d["max_printed"], parsed_max, n_text,
                    len(checks), overall, ";".join(failed), " | ".join(expl), "; ".join(notes)])

    with open(config.CHECKS / "phase1_checksum.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["det_id", "group", "subgroup", "determinand", "unit", "lod", "gac_printed",
                    "n_above_lod_printed", "n_above_lod_parsed", "n_above_gac_printed", "n_above_gac_parsed",
                    "min_printed", "min_parsed", "max_printed", "max_parsed", "n_text_results",
                    "n_comparisons", "result", "failed_comparisons", "explanation", "notes"])
        w.writerows(out)
    total = len(out)
    lines = [f"determinand rows checked: {total}",
             f"match (all available comparisons agree): {counts['match']}",
             f"mismatch: {counts['mismatch']} (explained by E1-E3: {counts['mismatch_explained']}; "
             f"unexplained: {counts['mismatch_unexplained']})",
             f"no printed statistics to compare: {counts['no_printed_statistics']}",
             "", "mismatches:"]
    for r in out:
        if r[17].startswith("mismatch"):
            lines.append(f"  {r[0]} {r[3]} [{r[4]}] {r[17]} failed={r[18]} | LOD printed {r[7]} / parsed {r[8]} | "
                         f"GAC printed {r[9]} / parsed {r[10]} | min {r[11]} / {r[12]} | max {r[13]} / {r[14]} | {r[19]}")
    lines += ["", "rows with no printed statistics:"]
    for r in out:
        if r[17] == "no_printed_statistics":
            lines.append(f"  {r[0]} {r[3]} [{r[4]}] parsed n={r[8]}")
    with open(config.CHECKS / "phase1_checksum_summary.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
