"""Phase 2: hole coordinates, sample-list cross-check, coverage against the Phase 1 table,
and cross-checks against the Phase 2 main text.

1. Coordinates: Delta-Simons Table 1 (config.P2_MAIN, pages config.P2_COORD_PAGES). Read by position:
   hole IDs are the fragments at the left edge of the table starting 'BH...'; Easting and Northing
   are two separate fragments in the right-hand column ('549021.007, ' then '182745.298').
   IDs and coordinate pairs are paired in page order and must be within 12 pt vertically.
2. Sample list: the HazWasteOnline 'Job summary' index (first HWOL file) vs the parsed sample blocks.
3. Coverage: every row of the Phase 1 screening table -> present / absent in the Phase 2 HWOL data.
4. Main-text cross-checks: figures quoted on pages 21-25 of the Phase 2 main text vs parsed data.

Outputs: data/phase2_holes.csv, checks/phase2_coverage.csv, checks/phase2_crosscheck.txt
Usage  : python.exe -I 05_phase2_holes_coverage.py
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from pypdf import PdfReader  # noqa: E402

KNOWN = {"BH054": ("549021.007", "182745.298"), "BH065": ("548964.38", "182199.74"),
         "BH057": ("549090.272", "182627.738")}
out_lines = []


def say(s=""):
    out_lines.append(s)


def fragments(page):
    out = []

    def visit(text, cm, tm, fd, fs):
        if text and text.strip():
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            out.append((x, y, text.strip()))
    page.extract_text(visitor_text=visit)
    return out


def norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()


def main():
    # ---------------- 1. coordinates ----------------
    reader = PdfReader(str(config.P2_MAIN))
    holes = []
    for pno in range(config.P2_COORD_PAGES[0], config.P2_COORD_PAGES[1] + 1):
        fr = fragments(reader.pages[pno - 1])
        cand = [(x, y, t) for x, y, t in fr if re.match(r"^BH\d{3}[A-Z]?(?=\s|$)", t)]
        left = Counter(round(x, 1) for x, _y, _t in cand).most_common(1)[0][0]   # x of the table's first column
        ids = [(y, t) for x, y, t in cand if abs(x - left) < 1.0]
        coords, pend = [], None
        for x, y, t in fr:
            m2 = re.match(r"^(\d{6}\.\d+),\s*(\d{6}\.\d+)$", t)
            m1 = re.match(r"^(\d{6}\.\d+),$", t)
            m0 = re.match(r"^(\d{6}\.\d+)$", t)
            if m2:
                coords.append((y, m2.group(1), m2.group(2)))
            elif m1:
                pend = (y, m1.group(1))
            elif m0 and pend:
                coords.append((pend[0], pend[1], m0.group(1)))
                pend = None
        if len(ids) != len(coords):
            say(f"p{pno}: {len(ids)} hole IDs but {len(coords)} coordinate pairs - page NOT used")
            continue
        for (yi, t), (yc, e, n) in zip(ids, coords):
            m = re.match(r"^(BH\d{3}[A-Z]?)(\s*\(Abandoned\))?\s*([\d.]+)?\s*(.*)$", t)
            note = ""
            if abs(yi - yc) > 12:
                note = (f"paired by order only: ID line is {abs(yi - yc):.1f} pt from the coordinate line "
                        f"(merged table cell)")
                say(f"   p{pno}: {m.group(1)} {note}")
            holes.append({"hole_id": m.group(1), "easting": e, "northing": n, "pairing_note": note,
                          "table1_row_text": norm_ws(t), "source_file": config.P2_MAIN.name, "source_page": pno})
    samples = list(csv.DictReader(open(config.DATA / "phase2_samples.csv", encoding="utf-8")))
    n_by_hole = Counter(s["hole_id"] for s in samples)
    with open(config.DATA / "phase2_holes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["hole_id", "easting", "northing", "n_samples_in_hazwasteonline", "sample_depths_m",
                    "table1_row_text", "pairing_note", "source_file", "source_page"])
        for h in holes:
            deps = ";".join(s["depth_m"] for s in samples if s["hole_id"] == h["hole_id"])
            w.writerow([h["hole_id"], h["easting"], h["northing"], n_by_hole.get(h["hole_id"], 0), deps,
                        h["table1_row_text"], h["pairing_note"], h["source_file"], h["source_page"]])
    say("1. COORDINATES (Delta-Simons Table 1)")
    say(f"   holes with coordinates: {len(holes)}: {', '.join(h['hole_id'] for h in holes)}")
    hmap = {h["hole_id"]: (h["easting"], h["northing"]) for h in holes}
    for k, v in KNOWN.items():
        say(f"   known check value {k} {v}: {'CONFIRMED' if hmap.get(k) == v else 'MISMATCH, parsed ' + str(hmap.get(k))}")
    missing = sorted(set(n_by_hole) - set(hmap))
    say(f"   sampled holes without coordinates: {missing if missing else 'none'}")
    same = defaultdict(list)
    for h in holes:
        same[(h["easting"], h["northing"])].append(h["hole_id"])
    for k, v in same.items():
        if len(v) > 1:
            say(f"   identical coordinates as printed for {v}: {k}")

    # ---------------- 2. sample list vs HWOL index ----------------
    r0 = PdfReader(str(config.P2_HWOL[0]))
    index = []
    for pi in range(len(r0.pages)):
        fr = fragments(r0.pages[pi])
        if not any(t == "Sample name" for _x, _y, t in fr):
            continue
        for i in range(len(fr) - 2):
            if re.match(r"^\d+$", fr[i][2]) and re.match(r"^BH\d{3}", fr[i + 1][2]):
                rest = " ".join(t for _x, y, t in fr[i + 2:i + 8] if abs(y - fr[i][1]) < 0.5)
                m = re.match(r"^([\d.]+)\s+(Non Hazardous|Hazardous)\b(.*?)(\d+)$", rest)
                if m:
                    index.append((int(fr[i][2]), fr[i + 1][2], m.group(1), m.group(2), int(m.group(4))))
                else:
                    say(f"   index row not parsed: {fr[i][2]} {fr[i + 1][2]} {rest}")
    say()
    say("2. SAMPLE LIST (HazWasteOnline 'Job summary' index vs parsed sample blocks)")
    say(f"   index rows: {len(index)}; parsed sample blocks: {len(samples)}")
    idx = {(n, d) for _i, n, d, _c, _p in index}
    blk = {(s["sample_ref"], s["depth_m"]) for s in samples}
    say(f"   (sample name, depth) pairs identical in both: {idx == blk}")
    if idx != blk:
        say(f"   only in index: {sorted(idx - blk)}; only in blocks: {sorted(blk - idx)}")
    cls_idx = Counter(c for *_r, c, _p in index)
    cls_blk = Counter(s["classification"] for s in samples)
    say(f"   classification in index: {dict(cls_idx)}; in blocks: {dict(cls_blk)}")

    # ---------------- 3. coverage ----------------
    p2 = list(csv.DictReader(open(config.DATA / "phase2_soil_long.csv", encoding="utf-8")))
    by_equiv = defaultdict(list)
    for r in p2:
        g, _, d = r["phase1_equivalent"].partition("|")
        for part in d.split(" + "):
            by_equiv[(g, part.strip())].append(r)
    dets = list(csv.DictReader(open(config.DATA / "phase1_determinands.csv", encoding="utf-8")))
    rows = []
    for d in dets:
        if d["row_type"] == "heading":
            continue
        hit = by_equiv.get((d["group"], d["determinand"]), [])
        if hit:
            names = sorted({h["determinand_printed"].split(" {")[0] for h in hit})
            eq = sorted({h["equivalence"] for h in hit})
            n = len({h["sample_ref"] for h in hit})
            ndet = sum(1 for h in hit if h["below_lod"] == "0")
            rows.append([d["det_id"], d["group"], d["subgroup"], d["determinand"], d["unit"], "present",
                         "; ".join(names), "/".join(eq), n, ndet])
        else:
            rows.append([d["det_id"], d["group"], d["subgroup"], d["determinand"], d["unit"], "absent", "", "", 0, 0])
    with open(config.CHECKS / "phase2_coverage.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["phase1_det_id", "phase1_group", "phase1_subgroup", "phase1_determinand", "unit",
                    "in_phase2_hazwasteonline", "phase2_printed_name", "equivalence", "phase2_n_samples",
                    "phase2_n_above_lod"])
        w.writerows(rows)
    say()
    say("3. COVERAGE of the Phase 1 screening-table rows by the Phase 2 HazWasteOnline data")
    grp = defaultdict(lambda: [0, 0])
    for r in rows:
        grp[r[1] or "(no group: sample properties and asbestos)"][0 if r[5] == "present" else 1] += 1
    say(f"   Phase 1 rows: {len(rows)}; present in Phase 2: {sum(1 for r in rows if r[5] == 'present')}; "
        f"absent: {sum(1 for r in rows if r[5] == 'absent')}")
    for g, (a, b) in grp.items():
        say(f"   {g}: present {a}, absent {b}")
    say("   present rows with equivalence 'approximate':")
    for r in rows:
        if "approximate" in r[7]:
            say(f"     {r[0]} {r[3]}  <-  {r[6]}")
    say("   absent rows in the groups General Inorganics / Heavy Metals / Monoaromatics / Petroleum Hydrocarbons "
        "and the asbestos rows:")
    for r in rows:
        if r[5] == "absent" and (r[1] in ("General Inorganics", "Heavy Metals / Metalloids",
                                          "Monoaromatics & Oxygenates", "Petroleum Hydrocarbons", "Total Phenols")
                                 or r[3].startswith("Asbestos")):
            say(f"     {r[0]} {r[3]}")
    say("   Phase 2 determinand counts (samples with the determinand / all 53):")
    cnt = Counter(r["plain_name"] for r in p2)
    say("     " + "; ".join(f"{k} {v}" for k, v in sorted(cnt.items())))

    # ---------------- 4. main text cross-checks ----------------
    say()
    say("4. CROSS-CHECK against the Phase 2 main text (Phase2_GCRA_p0001-0100.pdf)")
    text = {p: norm_ws(reader.pages[p - 1].extract_text() or "") for p in range(1, len(reader.pages) + 1)}

    def find(pattern, pages=None):
        return [p for p in (pages or sorted(text)) if re.search(pattern, text[p])]

    def val(sample_ref, plain):
        for r in p2:
            if r["sample_ref"] == sample_ref and r["plain_name"].startswith(plain):
                return r["value_raw"]
        return None

    def mx(plain):
        v = [(float(r["value_num"]), r["sample_ref"], r["depth_m"]) for r in p2
             if r["plain_name"].startswith(plain) and r["below_lod"] == "0"]
        return max(v) if v else None

    cy = [(r["sample_ref"], r["depth_m"], r["value_raw"]) for r in p2
          if r["plain_name"].startswith("cyanide") and r["below_lod"] == "0" and float(r["value_num"]) > 168]
    say(f"   '53 samples were tested for a range of inorganics' found on PDF page(s) {find(r'53 samples were tested')}; "
        f"parsed sample blocks = {len(samples)}")
    say(f"   '560mg/l at BH068' / '220mg/l at BH070A' found on PDF page(s) {find(r'220mg/l at BH070A.*560mg/l at BH068')} "
        f"(the text prints the unit as mg/l; Table 7 heads the column mg/kg)")
    say(f"   parsed cyanide: BH068 4.3 m = {val('BH068', 'cyanide')}; BH070A[3] 2.5 m = {val('BH070A[3]', 'cyanide')}; "
        f"all parsed cyanide results above 168 mg/kg: {cy}")
    say(f"   Table 7 line 'Total cyanide MG 168 560 53 2' found on PDF page(s) {find(r'Total cyanide MG 168 560 53 2')}")
    a, l = mx("arsenic"), mx("lead")
    say(f"   parsed arsenic maximum: {a}; the figure '630' appears in the main text on PDF page(s) "
        f"{find(r'(?<![\\d.,])630(?![\\d])')}")
    say(f"   parsed lead maximum: {l}; the figure '1,700' or '1700' appears in the main text on PDF page(s) "
        f"{find(r'(?<![\\d.,])1,?700(?![\\d])')}")
    say(f"   strata split quoted in the main text: 'of these 41 were from the Made Ground, ten were from Alluvium "
        f"and two were from peat' found on PDF page(s) {find(r'41 were from the Made Ground, ten were from Alluvium and two were from peat')}")
    say("   NOTE: the HazWasteOnline blocks do not state the stratum of a sample, so the 41 / 10 / 2 split cannot "
        "be reproduced at sample level from the machine-readable data.")

    with open(config.CHECKS / "phase2_crosscheck.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines) + "\n")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(out_lines))


if __name__ == "__main__":
    main()
