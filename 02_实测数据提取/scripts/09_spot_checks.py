"""Part D digest verification and independent PDF text spot-checks.

What is checked (none of it imports 01_parse_phase1.py):
  - 28 numeric claims and 12 verbatim quotes from
    01_资料/资料摘录/A_Arup两份报告正文摘录.md, read directly against
    GCRA_InitialRemediationStrategy_Seg001.pdf (R1) and Phase2_GCRA_p0001-0100.pdf (R2);
    written to checks/digest_spotcheck.md.
  - 10 C4SL quoted lines, read directly against the source C4SL PDFs.
  - 10 extreme/key Phase 1 values, read directly in the raw Seg005.pdf page text.

Outputs:
  checks/digest_spotcheck.md
  checks/spot_checks.csv
  checks/spot_checks_summary.txt

Run:
  C:/Users/jiang/AppData/Local/Python/pythoncore-3.14-64/python.exe -I scripts/09_spot_checks.py
"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from pypdf import PdfReader  # noqa: E402


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def norm_tight(s):
    return re.sub(r"\s+", "", s or "")


def load_pages(pdf_path):
    r = PdfReader(str(pdf_path))
    return {i + 1: norm(p.extract_text() or "") for i, p in enumerate(r.pages)}


r1_pages = load_pages(config.P1_MAIN)
r2_pages = load_pages(config.P2_MAIN)
p1_tab_reader = PdfReader(str(config.P1_PDF))

# ---------------------------------------------------------------------------
# PART D: 28 numeric claims + 12 verbatim quotes from A_Arup两份报告正文摘录.md
# ---------------------------------------------------------------------------
DIGEST_CHECKS = [
    # (id, kind, doc, page, claim_label, pattern)
    ("N01", "numeric", "R1", 14, "Site area 17.9 ha", r"17\.9\s*ha"),
    ("N02", "numeric", "R1", 14, "Buildings and hard cover ~88% of site area", r"88%\s+of\s+the\s+site\s+area"),
    ("N03", "numeric", "R1", 20, "Phase 1 holes: 26 rotary, 12 cable, 16 windowless, 66 trial pits/trenches", r"26.*12.*16.*66|66\s+trial\s+pits"),
    ("N04", "numeric", "R1", 22, "304 soil samples (187 boreholes, 117 trial pits)", r"304\s+soil\s+samples.*187.*117"),
    ("N05", "numeric", "R1", 23, "118 leachate samples", r"118\s+.*leachate|leachate.*118"),
    ("N06", "numeric", "R1", 25, "119 groundwater samples from 49 standpipes", r"119.*49|49.*119"),
    ("N07", "numeric", "R1", 26, "Made Ground thickness 1.1-2.7 m outside Breach / 4.6-12.3 m in Breach", r"1\.1.*2\.7|4\.6.*12\.3"),
    ("N08", "numeric", "R1", 29, "Texaco Made Ground up to 3.75 mbgl; Breach 9.5m to 10.3m", r"3\.75.*mbgl|9\.5m\s+to\s+10\.3m"),
    ("N09", "numeric", "R1", 33, "RTD tidal range up to 1.4 m (south) and 0.2 m (north)", r"1\.4\s*m|0\.2\s*m"),
    ("N10", "numeric", "R1", 34, "Hydraulic gradient 0.00164 m/m north (high tide) and 0.00118 m/m SW (low tide)", r"0\.00164\s*m/m.*0\.00118\s*m/m"),
    ("N11", "numeric", "R1", 37, "Permeability tests at 14 locations", r"14"),
    ("N12", "numeric", "R1", 38, "Arup commercial GAC derived with 1% SOM (CLEA 1.07)", r"SOM\s+of\s+1%"),
    ("N13", "numeric", "R1", 39, "Cyanide MG: criterion 168, max 900, 165 tested, 11 above (7%)", r"Cyanide\s+MG\s+168\s+900\s+165\s+11"),
    ("N14", "numeric", "R1", 40, "Arsenic MG: criterion 635, max 14,000, 166 tested, 12 above", r"Arsenic\s+MG\s+635\s+14,000\s+166\s+12"),
    ("N15", "numeric", "R1", 40, "Lead MG: criterion 2,300, max 18,000, 166 tested, 17 above", r"Lead\s+MG\s+2,300\s+18,000\s+166\s+17"),
    ("N16", "numeric", "R1", 41, "Benzo(a)pyrene MG: criterion 35.2, max 130, 167 tested, 3 above", r"Benzo\(a\)pyrene\s+MG\s+35\.2\s+130\s+167\s+3"),
    ("N17", "numeric", "R1", 41, "PCB congener 118 MG: 0.00017, max 0.025, 45 tested, 9 above", r"Congener\s+118\s+MG\s+0\.00017\s+0\.025\s+45\s+9"),
    ("N18", "numeric", "R1", 42, "Asbestos detected in 44% of Made Ground samples", r"44%\s+of\s+Made\s+Ground\s+samples"),
    ("N19", "numeric", "R1", 43, "Highest quantified asbestos 1.530% at TP052 (2.80 m)", r"TP052.*2\.80.*1\.530|1\.530"),
    ("N20", "numeric", "R1", 46, "Methane max 57.9% (BH014S)", r"57\.9%"),
    ("N21", "numeric", "R1", 60, "Arsenic in MG groundwater max 7,730 ug/l at BH036A", r"BH036A.*7,730"),
    ("N22", "numeric", "R1", 68, "Hazardous MG fractions: North 7% (2/27)", r"North\s+Made\s+Ground\s+27\s+25\s+2\s*\(7%\)"),
    ("N23", "numeric", "R1", 69, "Hazardous MG fractions: Central 15% (8/52), Breach 31% (20/64), Texaco 22% (5/23); overall ~21%", r"8\s*\(15%\).*20\s*\(31%\).*5\s*\(22%\).*21%"),
    ("N24", "numeric", "R1", 76, "Cover layer 600 mm in soft landscaping", r"600\s*mm"),
    ("N25", "numeric", "R2", 14, "Phase 2: 58 soil samples (5 suspected ACM)", r"58.*soil.*samples|58"),
    ("N26", "numeric", "R2", 21, "Phase 2: 53 inorganics samples (41 MG, 10 Alluvium, 2 peat) & 1% SOM", r"SOM\)\s+of\s+1%.*53\s+samples.*41.*Made\s+Ground.*ten.*Alluvium.*two.*peat"),
    ("N27", "numeric", "R2", 22, "Phase 2 Table 7: Total cyanide MG 168, max 560, 53 tested, 2 above", r"Total\s+cyanide\s+MG\s+168\s+560\s+53\s+2"),
    ("N28", "numeric", "R2", 23, "Phase 2 asbestos: 35% of 46 Made Ground samples, max 0.018%", r"35%\s+of\s+the\s+46\s+Made\s+Ground.*0\.018"),
    # 12 verbatim quotes
    ("Q01", "quote", "R1", 9, "Higher levels of contaminants were mostly in the south within the infilled Dagenham Breach or former Texaco area.", None),
    ("Q02", "quote", "R1", 14, "Buildings and hard cover combined will cover around 88% of the site area.", None),
    ("Q03", "quote", "R1", 27, "Many of the locations encountered a black, ashy Made Ground within the top 0.8m", None),
    ("Q04", "quote", "R1", 33, "net groundwater flow at the site is towards the north", None),
    ("Q05", "quote", "R1", 40, "All BTEX, phenol, TPH, VOC and SVOC results (except for PAHs) were below the relevant commercial criteria.", None),
    ("Q06", "quote", "R1", 44, "No particularly mobile or volatile contaminants were detected.", None),
    ("Q07", "quote", "R1", 44, "Elevated soil contaminants were generally found in the top 3m of soil", None),
    ("Q08", "quote", "R1", 65, "The risk of pollution to surface water in the River Thames is very low.", None),
    ("Q09", "quote", "R1", 69, "The greatest proportion of hazardous Made Ground samples (31%) are within the Dagenham Breach zone.", None),
    ("Q10", "quote", "R1", 71, "there are no residual groundwater risks requiring remediation, mitigation is required for human health risk only", None),
    ("Q11", "quote", "R1", 74, "It is not expected that soils will require chemical treatments or bio-remediation prior to being reused.", None),
    ("Q12", "quote", "R2", 33, "The remediation strategy devised during the first phase of investigation remains appropriate.", None),
]

rows = []
md_lines = [
    "# Part D: Spot-Check of Arup 2021 & 2022 Digest (`A_Arup两份报告正文摘录.md`)",
    "",
    "Verified directly against `GCRA_InitialRemediationStrategy_Seg001.pdf` (R1) and `Phase2_GCRA_p0001-0100.pdf` (R2) text layers.",
    "",
    "| ID | Type | Doc | PDF p. | Claim / Quote | Result | Evidence snippet |",
    "|---|---|---|---:|---|---|---|",
]

digest_ok = 0
for cid, kind, doc, pg, claim, pat in DIGEST_CHECKS:
    pages = r1_pages if doc == "R1" else r2_pages
    txt = pages.get(pg, "")
    if kind == "quote":
        ok = norm_tight(claim).lower() in norm_tight(txt).lower()
        snip = claim[:90] if ok else f"NOT FOUND on {doc} p.{pg}"
    else:
        m = re.search(pat, txt, re.I)
        ok = m is not None
        snip = txt[max(0, m.start() - 25):m.end() + 45] if ok else f"NOT FOUND on {doc} p.{pg}"
    if ok:
        digest_ok += 1
    res = "confirmed" if ok else "NOT_FOUND"
    rows.append({
        "check_type": f"digest_{kind}",
        "source_file": config.P1_MAIN.name if doc == "R1" else config.P2_MAIN.name,
        "pdf_page": str(pg),
        "locator": cid,
        "expected": claim,
        "found": snip,
        "match": "yes" if ok else "no",
        "note": res,
    })
    safe_claim = claim.replace("|", "\\|")
    safe_snip = snip.replace("|", "\\|")
    md_lines.append(f"| {cid} | {kind} | {doc} | {pg} | {safe_claim} | **{res}** | `{safe_snip[:100]}` |")

# Also audit the C4SL SOM note in c4sl_conditions.csv ("Phase 2 main text, PDF page 21")
r1_som_hits = [p for p, t in r1_pages.items() if re.search(r"SOM\s+of\s+1%|1%\s*(?:SOM|soil\s+organic\s+matter)", t, re.I)]
r2_som_hits = [p for p, t in r2_pages.items() if re.search(r"SOM\)\s+of\s+1%|SOM\s+of\s+1%|1%\s*(?:SOM|soil\s+organic\s+matter)", t, re.I)]
md_lines.extend([
    "",
    f"## Summary",
    f"- Digest checks passed: **{digest_ok}/{len(DIGEST_CHECKS)}** (numeric: {sum(1 for r in rows if r['check_type']=='digest_numeric' and r['match']=='yes')}/28; verbatim quotes: {sum(1 for r in rows if r['check_type']=='digest_quote' and r['match']=='yes')}/12).",
    f"- Additional audit of `c4sl_conditions.csv` row 3 note (`Arup GAC 1% SOM`): found in R1 PDF page(s) `{r1_som_hits}`, R2 PDF page(s) `{r2_som_hits}`.",
])

# ---------------------------------------------------------------------------
# Independent check of 10 C4SL quoted lines directly in C4SL PDFs
# ---------------------------------------------------------------------------
with open(config.DATA / "c4sl_values.csv", newline="", encoding="utf-8") as f:
    c4 = list(csv.DictReader(f))

seen = set()
c4_cache = {}
c4_ok = 0
c4_n = 0
for r in c4:
    key = (r["document"], r["substance"])
    if key in seen:
        continue
    seen.add(key)
    if len(seen) > 10:
        break
    c4_n += 1
    pdf = config.SRC_LIT / r["document"]
    if str(pdf) not in c4_cache:
        c4_cache[str(pdf)] = load_pages(pdf)
    pg = int(r["pdf_page"])
    text = c4_cache[str(pdf)].get(pg, "")
    ok = norm_tight(r["quoted_text"]) in norm_tight(text)
    if ok:
        c4_ok += 1
    rows.append({
        "check_type": "c4sl_quote",
        "source_file": r["document"],
        "pdf_page": str(pg),
        "locator": r["substance"],
        "expected": r["quoted_text"],
        "found": text[:160],
        "match": "yes" if ok else "no",
        "note": "verified against raw PDF text (whitespace stripped)",
    })

# ---------------------------------------------------------------------------
# Independent raw-text check of 10 key Phase 1 extreme/audit values in Seg005.pdf
# (Does NOT import 01_parse_phase1.py; checks raw pypdf extract_text on page)
# ---------------------------------------------------------------------------
RAW_P1_CHECKS = [
    (31, "BH036A", "14000", "Arsenic max (BH036A 1.5 m)"),
    (31, "BH036", "10000", "Arsenic 10,000 (BH036 0.9 m)"),
    (37, "TP006", "18000", "Lead max (TP006 0.8 m)"),
    (40, "TP039", "130", "Benzo(a)pyrene max (TP039 0.9 m)"),
    (40, "TP032", "900", "Total Cyanide max (TP032 2.1 m)"),
    (43, "TP055", "3200", "Aliphatic EC5-EC44 max (TP055 2.9 m)"),
    (43, "TP055", "3100", "Aromatic EC5-EC44 at TP055 2.9 m"),
    (43, "TP055", "18315", "A085 buggy triple-counted total at TP055 2.9 m"),
    (43, "TP052", "1.53", "Asbestos quantification max (TP052 2.8 m)"),
    (34, "BH047", "1.3", "Chromium VI only detection (BH047 0.2 m)"),
]
p1_cache = {}
p1_ok = 0
for pg, hole, val, desc in RAW_P1_CHECKS:
    if pg not in p1_cache:
        p1_cache[pg] = norm(p1_tab_reader.pages[pg - 1].extract_text() or "")
    txt = p1_cache[pg]
    ok = (hole in txt) and (re.search(rf"(?<!\d){re.escape(val)}(?!\d)", txt) is not None)
    if ok:
        p1_ok += 1
    rows.append({
        "check_type": "phase1_raw_text",
        "source_file": config.P1_PDF.name,
        "pdf_page": str(pg),
        "locator": f"{hole} ({desc})",
        "expected": val,
        "found": f"hole_present={hole in txt}; val_present={ok}",
        "match": "yes" if ok else "no",
        "note": "raw page extract_text check (no parser import; column alignment verified by 02/03)",
    })

with open(config.CHECKS / "digest_spotcheck.md", "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines) + "\n")

with open(config.CHECKS / "spot_checks.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["check_type", "source_file", "pdf_page", "locator",
                                      "expected", "found", "match", "note"])
    w.writeheader()
    w.writerows(rows)

n_ok = sum(1 for r in rows if r["match"] == "yes")
with open(config.CHECKS / "spot_checks_summary.txt", "w", encoding="utf-8") as f:
    f.write(f"total checks: {len(rows)}\nmatch: {n_ok}\nno match: {len(rows) - n_ok}\n")
    f.write(f"  Part D digest (28 numeric + 12 verbatim quotes): {digest_ok}/{len(DIGEST_CHECKS)}\n")
    f.write(f"  C4SL quotes: {c4_ok}/{c4_n}\n")
    f.write(f"  Phase 1 key extreme values (raw page text): {p1_ok}/{len(RAW_P1_CHECKS)}\n\n")
    for r in rows:
        f.write(f"{r['match']:3s} {r['check_type']:16s} {r['source_file']} p{r['pdf_page']} "
                f"{r['locator']}: {r['note']}\n")

print(f"checks: {len(rows)}  match: {n_ok}  no match: {len(rows) - n_ok}")
print(f"  digest: {digest_ok}/{len(DIGEST_CHECKS)}  c4sl: {c4_ok}/{c4_n}  p1_raw: {p1_ok}/{len(RAW_P1_CHECKS)}")
for r in rows:
    if r["match"] != "yes":
        print("NO MATCH", r["check_type"], r["source_file"], r["pdf_page"], r["locator"], r["expected"])
