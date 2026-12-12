"""Phase 2 (2022) soil concentrations from the HazWasteOnline report MREZD-ULCYJ-HYA2L -> CSV.

Each sample has a block "Classification of sample: <name>" with Sample Depth, Moisture content
and a determinand table with the columns
    # | Determinand | (CLP note) | User entered data | Conv. Factor | Compound conc. |
    Classification value | Conc. Not Used
The value taken is the "User entered data" column = the laboratory concentration typed into
HazWasteOnline. "Compound conc." (= entered value x conversion factor x moisture correction)
is recorded alongside only so that the parse can be checked.

Columns are separated by x position (pypdf visitor_text; the text layer runs the columns
together, e.g. lead prints as "186mg/kg" = CLP note "1" + value "86"). x bands, in PDF points:
    row number 90-100 | name and code lines 110-285 | CLP note 285-300 | user value 300-342 |
    user unit 342-356 | conv. factor 356-392 | compound conc. 392-430 | its unit 430-445 |
    classification value 445-512 | conc. not used >= 512

Built-in check per row: entered value x factor x (1 - moisture/100) must reproduce the printed
compound concentration (wet-weight correction as stated in each block) within 1.5 % + 0.002.
For '<' (below LOD) entries the report applies the factor but no moisture correction, so the
check is entered x factor = compound conc.

Inputs : config.P2_HWOL (three PDF parts)
Outputs: data/phase2_soil_long.csv, data/phase2_samples.csv, checks/phase2_parse_log.txt
Usage  : python.exe -I 04_parse_phase2.py
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from pypdf import PdfReader  # noqa: E402

X_HASH = 96.96      # x of the '#' header cell on the reference layout
HEADER_TEXTS = {"#", "Determinand", "User entered data", "Conv.", "Factor", "Compound conc.", "Classification",
                "value", "Conc. Not", "Used", "EU CLP index", "number", "EC Number", "CAS Number", "MC Applied",
                "MC", "Applied", "CLP Note"}
RE_FURNITURE = re.compile(r"^(Report created by .*|www\.hazwasteonline\.com|MREZD-ULCYJ-HYA2L|Page \d+ of \d+)$")
RE_CLP = re.compile(r"^\d{3}-\d{3}-\d{2}-[\dX]$")
RE_VAL = re.compile(r"^(<)?\s*(-?\d+(?:\.\d+)?)$")
log_lines = []

# Printed HazWasteOnline name (text before ' {' or the whole name) -> plain substance name,
# the Phase 1 table row it corresponds to ("group|determinand"), and how close the correspondence is:
#   same         same analyte
#   approximate  related but not the same quantity (see README)
#   none         no row of the Phase 1 table corresponds
PLAIN = {
    "pH": ("pH", "General Inorganics|pH - Automated", "same"),
    "antimony": ("antimony", "Heavy Metals / Metalloids|Antimony (aqua regia extractable)", "same"),
    "arsenic": ("arsenic", "Heavy Metals / Metalloids|Arsenic (aqua regia extractable)", "same"),
    "beryllium": ("beryllium", "Heavy Metals / Metalloids|Beryllium (aqua regia extractable)", "same"),
    "boron": ("boron", "Heavy Metals / Metalloids|Boron (water soluble)", "approximate"),
    "cadmium": ("cadmium", "Heavy Metals / Metalloids|Cadmium (aqua regia extractable)", "same"),
    "chromium in chromium(III) compounds": ("chromium (III)", "Heavy Metals / Metalloids|Chromium (aqua regia extractable)", "approximate"),
    "chromium in chromium(VI) compounds": ("chromium (VI)", "Heavy Metals / Metalloids|Chromium (hexavalent)", "same"),
    "copper": ("copper", "Heavy Metals / Metalloids|Copper (aqua regia extractable)", "same"),
    "lead": ("lead", "Heavy Metals / Metalloids|Lead (aqua regia extractable)", "same"),
    "mercury": ("mercury", "Heavy Metals / Metalloids|Mercury (aqua regia extractable)", "same"),
    "nickel": ("nickel", "Heavy Metals / Metalloids|Nickel (aqua regia extractable)", "same"),
    "selenium": ("selenium", "Heavy Metals / Metalloids|Selenium (aqua regia extractable)", "same"),
    "vanadium": ("vanadium", "Heavy Metals / Metalloids|Vanadium (aqua regia extractable)", "same"),
    "zinc": ("zinc", "Heavy Metals / Metalloids|Zinc (aqua regia extractable)", "same"),
    "cyanides": ("cyanide (total, see README)", "General Inorganics|Total Cyanide", "same"),
    "acenaphthene": ("acenaphthene", "Speciated PAHs|Acenaphthene", "same"),
    "acenaphthylene": ("acenaphthylene", "Speciated PAHs|Acenaphthylene", "same"),
    "anthracene": ("anthracene", "Speciated PAHs|Anthracene", "same"),
    "benzo[a]anthracene": ("benzo(a)anthracene", "Speciated PAHs|Benzo(a)anthracene", "same"),
    "benzo[a]pyrene; benzo[def]chrysene": ("benzo(a)pyrene", "Speciated PAHs|Benzo(a)pyrene", "same"),
    "benzo[b]fluoranthene": ("benzo(b)fluoranthene", "Speciated PAHs|Benzo(b)fluoranthene", "same"),
    "benzo[ghi]perylene": ("benzo(ghi)perylene", "Speciated PAHs|Benzo(ghi)perylene", "same"),
    "benzo[k]fluoranthene": ("benzo(k)fluoranthene", "Speciated PAHs|Benzo(k)fluoranthene", "same"),
    "chrysene": ("chrysene", "Speciated PAHs|Chrysene", "same"),
    "dibenz[a,h]anthracene": ("dibenz(a,h)anthracene", "Speciated PAHs|Di-benzo(a,h)anthracene", "same"),
    "fluoranthene": ("fluoranthene", "Speciated PAHs|Fluoranthene", "same"),
    "fluorene": ("fluorene", "Speciated PAHs|Fluorene", "same"),
    "indeno[123-cd]pyrene": ("indeno(1,2,3-cd)pyrene", "Speciated PAHs|Indeno(1,2,3-cd)pyrene", "same"),
    "naphthalene": ("naphthalene", "Speciated PAHs|Naphthalene", "same"),
    "phenanthrene": ("phenanthrene", "Speciated PAHs|Phenanthrene", "same"),
    "pyrene": ("pyrene", "Speciated PAHs|Pyrene", "same"),
    "TPH (C6 to C40) petroleum group": ("TPH C6-C40 (single total)", "Petroleum Hydrocarbons|Total TPH - Aliphatic and Aromatic", "approximate"),
    "benzene": ("benzene", "Monoaromatics & Oxygenates|Benzene", "same"),
    "toluene": ("toluene", "Monoaromatics & Oxygenates|Toluene", "same"),
    "ethylbenzene": ("ethylbenzene", "Monoaromatics & Oxygenates|Ethylbenzene", "same"),
    "xylene": ("xylene (total)", "Monoaromatics & Oxygenates|p & m-xylene + o-xylene", "approximate"),
    "tert-butyl methyl ether; MTBE; 2-methoxy-2-methylpropane": ("MTBE", "Monoaromatics & Oxygenates|MTBE (Methyl Tertiary Butyl Ether)", "same"),
    "phenol": ("phenol", "Total Phenols|Total Phenols (monohydric)", "approximate"),
    "1,1-dichloroethane and 1,2-dichloroethane (combined)": ("1,1- and 1,2-dichloroethane (combined)", "VOCs|1,1-Dichloroethane + 1,2-Dichloroethane", "approximate"),
    "carbon tetrachloride; tetrachloromethane": ("tetrachloromethane", "VOCs|Tetrachloromethane", "same"),
    "trichloroethylene; trichloroethene": ("trichloroethene", "VOCs|Trichloroethene", "same"),
    "vinyl chloride; chloroethylene": ("vinyl chloride", "VOCs|Vinyl Chloride", "same"),
    "hexachlorobenzene": ("hexachlorobenzene", "SVOCs|Hexachlorobenzene", "same"),
    "dibenzofuran": ("dibenzofuran", "SVOCs|Dibenzofuran", "same"),
}


def plain_name(printed):
    key = printed.split(" {")[0].strip()
    return PLAIN.get(key, ("", "", ""))


def log(m):
    log_lines.append(m)


def fragments(page):
    out = []

    def visit(text, cm, tm, fd, fs):
        if text and text.strip():
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            out.append((x, y, text.strip(), (fd or {}).get("/BaseFont", "")))
    page.extract_text(visitor_text=visit)
    return out


def num(raw):
    m = RE_VAL.match(raw.replace(" ", ""))
    if not m:
        return "", ""
    return m.group(2), (1 if m.group(1) else 0)


def finish_row(row, sample, rows):
    if row is None:
        return
    name = " ".join(row["name"]).strip()
    name = re.sub(r"\s+", " ", name)
    val_raw = "".join(t for _x, t in sorted(row["val"]))
    unit = " ".join(t for _x, t in sorted(row["unit"]))
    conv = "".join(t for _x, t in sorted(row["conv"]))
    comp_raw = "".join(t for _x, t in sorted(row["comp"]))
    comp_unit = " ".join(t for _x, t in sorted(row["compunit"]))
    cls = "".join(t for _x, t in sorted(row["cls"]))
    notused = "".join(t for _x, t in sorted(row["notused"]))
    note = "".join(t for _x, t in sorted(row["note"]))
    # value and unit may share one fragment, e.g. '<1 mg/kg'
    m = re.match(r"^(<?\s*-?[\d.]+)\s*([A-Za-zµ%/]+.*)$", val_raw)
    if m and not unit:
        val_raw, unit = m.group(1).strip(), m.group(2).strip()
    m = re.match(r"^(<?\s*-?[\d.]+)\s*([A-Za-zµ%/]+.*)$", comp_raw)
    if m and not comp_unit:
        comp_raw, comp_unit = m.group(1).strip(), m.group(2).strip()
    v, lt = num(val_raw)
    c, clt = num(comp_raw)
    check = "na"
    if v != "" and c != "" and unit == comp_unit and unit in ("mg/kg", "µg/kg", "%"):
        f = float(conv) if conv else 1.0
        mc = sample["moisture_pct"]
        if lt == 1:
            exp = float(v) * f
        elif sample["moisture_correction"].lower().startswith("(wet weight") and mc != "":
            exp = float(v) * f * (1 - float(mc) / 100.0)
        elif sample["moisture_correction"].lower().startswith("(dry weight") and mc != "":
            exp = float(v) * f * 100.0 / (100.0 + float(mc))
        else:
            exp = float(v) * f
        check = "ok" if abs(exp - float(c)) <= 0.015 * abs(float(c)) + 0.002 and lt == clt else "FAIL"
        if check == "FAIL":
            log(f"{row['file']} p{row['page']} {sample['sample_ref']} row {row['no']} '{name}': "
                f"entered {val_raw} x factor {conv or '1'} x moisture -> expected {exp:.4g}, printed compound conc {comp_raw}")
    if v == "":
        log(f"{row['file']} p{row['page']} {sample['sample_ref']} row {row['no']} '{name}': "
            f"user-entered value not numeric: '{val_raw}' (kept as text, value_num empty)")
    plain, p1_det, equiv = plain_name(name)
    rows.append([sample["hole_id"], sample["sample_ref"], sample["depth_m"], row["no"], name, plain, p1_det, equiv, note,
                 val_raw, v, lt, unit, conv, comp_raw, comp_unit, cls, notused, check,
                 row["file"], row["page"], row["report_page"]])


def main():
    rows, samples = [], []
    sample, row, in_table = None, None, False
    expect = None                      # 'name' / 'depth' / 'mc' / 'mctype'
    for pdf in config.P2_HWOL:
        reader = PdfReader(str(pdf))
        for pi, page in enumerate(reader.pages):
            pno = pi + 1
            fr = fragments(page)
            rp = next((t for _x, _y, t, _f in fr if re.match(r"^Page \d+ of \d+$", t)), "")
            first_row_seen = False
            name_ys = set()
            # odd/even report pages are shifted horizontally (mirrored margins): normalise x so that
            # the '#' header cell sits at X_HASH. Pages without a table header keep offset 0.
            hx = [x for x, _y, t, _f in fr if t == "#"]
            dx = (hx[0] - X_HASH) if hx else 0.0
            if hx and sample is not None and abs(dx) > 0.5 and abs(dx + 26.64) > 1.5:
                log(f"{pdf.name} p{pno}: unusual horizontal offset {dx:.2f}")
            for x, y, t, font in fr:
                x -= dx
                tn = t.replace(" ", "")          # some pages carry stray kerning spaces ('T otal:', 'HY A2L')
                if RE_FURNITURE.match(t) or tn in ("MREZD-ULCYJ-HYA2L", "www.hazwasteonline.com")                         or re.match(r"^Page\d+of\d+$", tn):
                    continue
                if t.startswith("Classification of sample:"):
                    finish_row(row, sample, rows)
                    row = None
                    ref = t.split(":", 1)[1].strip()
                    sample = {"sample_ref": ref, "hole_id": re.sub(r"\[\d+\]$", "", ref), "depth_m": "",
                              "depth_raw": "", "moisture_pct": "", "moisture_correction": "", "classification": "",
                              "file": pdf.name, "page": pno, "report_page": rp, "n_rows": 0}
                    samples.append(sample)
                    in_table, expect = False, "classification"
                    continue
                if sample is None:
                    continue
                if expect == "classification":
                    sample["classification"] = t
                    expect = None
                    continue
                if t == "Sample name:":
                    expect = "name"
                    continue
                if t == "Sample Depth:":
                    expect = "depth"
                    continue
                if t == "Moisture content:":
                    expect = "mc"
                    continue
                if expect == "name":
                    if t != sample["sample_ref"]:
                        log(f"{pdf.name} p{pno}: 'Sample name' {t} differs from block title {sample['sample_ref']}")
                    expect = None
                    continue
                if expect == "depth":
                    sample["depth_raw"] = t
                    m = re.match(r"^(-?[\d.]+)\s*m$", t)
                    if m:
                        sample["depth_m"] = m.group(1)
                    else:
                        log(f"{pdf.name} p{pno} {sample['sample_ref']}: depth not parsed: '{t}'")
                    expect = None
                    continue
                if expect == "mc":
                    m = re.match(r"^([\d.]+)\s*%$", t)
                    if m:
                        sample["moisture_pct"] = m.group(1)
                    else:
                        log(f"{pdf.name} p{pno} {sample['sample_ref']}: moisture not parsed: '{t}'")
                    expect = "mctype"
                    continue
                if expect == "mctype":
                    sample["moisture_correction"] = t
                    expect = None
                    continue
                if t == "#" and 90 <= x <= 100:
                    in_table = True
                    continue
                if tn.startswith("Total:") or t == "Key":
                    finish_row(row, sample, rows)
                    row, in_table = None, False
                    continue
                if not in_table or t in HEADER_TEXTS:
                    continue
                if 90 <= x <= 100 and re.match(r"^\d+$", t):
                    finish_row(row, sample, rows)
                    row = {"no": int(t), "y": y, "name": [], "val": [], "unit": [], "conv": [], "comp": [],
                           "compunit": [], "cls": [], "notused": [], "note": [], "file": pdf.name, "page": pno,
                           "report_page": rp}
                    sample["n_rows"] += 1
                    first_row_seen = True
                    name_ys = set()
                    continue
                if row is None:
                    log(f"{pdf.name} p{pno}: fragment before first row ignored: '{t}' at x={x:.1f}")
                    continue
                if 110 <= x < 285:
                    # name lines start at x = 115.9 (117.7 when continued on the next page);
                    # CLP index lines start at x = 114.0, EC numbers at 171.4, CAS numbers at 228.7
                    if RE_CLP.match(t) and abs(x - 114.0) < 0.6:
                        continue
                    if 115.0 <= x <= 119.0:
                        name_ys.add(round(y, 1))
                    if round(y, 1) in name_ys:
                        row["name"].append(t)
                    continue                         # EC / CAS number lines
                if not first_row_seen:
                    log(f"{pdf.name} p{pno}: value-zone fragment '{t}' at x={x:.1f} before first row number of the page "
                        f"(belongs to row {row['no']} of {sample['sample_ref']} continued from previous page) - ignored")
                    continue
                if abs(y - row["y"]) > 1.0:
                    log(f"{pdf.name} p{pno} {sample['sample_ref']} row {row['no']}: value-zone fragment '{t}' "
                        f"at x={x:.1f} is {y - row['y']:.1f} pt off the row line - ignored")
                    continue
                key = ("note" if x < 300 else "val" if x < 342 else "unit" if x < 356 else "conv" if x < 392
                       else "comp" if x < 430 else "compunit" if x < 445 else "cls" if x < 512 else "notused")
                row[key].append((x, t))
    finish_row(row, sample, rows)

    with open(config.DATA / "phase2_soil_long.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["hole_id", "sample_ref", "depth_m", "row_no", "determinand_printed", "plain_name",
                    "phase1_equivalent", "equivalence", "clp_note",
                    "value_raw", "value_num", "below_lod", "unit", "conv_factor", "compound_conc_raw",
                    "compound_conc_unit", "classification_value", "conc_not_used", "recalc_check",
                    "source_file", "source_page", "report_page"])
        w.writerows(rows)
    with open(config.DATA / "phase2_samples.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        cols = ["sample_ref", "hole_id", "depth_m", "depth_raw", "moisture_pct", "moisture_correction",
                "classification", "n_rows", "file", "page", "report_page"]
        w.writerow(cols)
        for s in samples:
            w.writerow([s[c] for c in cols])
    chk = Counter(r[18] for r in rows)
    summary = [f"sample blocks: {len(samples)}; distinct hole IDs: {len({s['hole_id'] for s in samples})}",
               f"determinand rows: {len(rows)}",
               f"recalculation check (entered x factor x moisture = compound conc.): {dict(chk)}",
               f"rows per sample: {dict(Counter(s['n_rows'] for s in samples))}",
               f"units: {dict(Counter(r[12] for r in rows))}",
               f"rows whose printed name is not in the PLAIN mapping: {sum(1 for r in rows if r[5] == '')}",
               f"log messages: {len(log_lines)}"]
    with open(config.CHECKS / "phase2_parse_log.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(summary) + "\n\n" + "\n".join(log_lines) + "\n")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(summary))
    print("\n".join(log_lines[:40]))


if __name__ == "__main__":
    main()
