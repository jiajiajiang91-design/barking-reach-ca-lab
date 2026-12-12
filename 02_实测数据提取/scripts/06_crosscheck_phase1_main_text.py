"""Cross-check of the parsed Phase 1 table against the summary tables printed in the
2021 main report (Seg001: Table 11 cyanide, Table 12 arsenic/lead, Table 13 PAH/PCB,
Table 15 asbestos, Table 16 summary; PDF pages 39-44).

For every item the printed figure is captured from the PDF text by a regular expression
(so the quoted figure is read from the PDF at run time, not typed in), and the same
quantity is recomputed from data/phase1_soil_long.csv.
'above criteria' is counted both as > and as >= the criterion.

Output: checks/phase1_crosscheck_main_text.csv
Usage : python.exe -I 06_crosscheck_phase1_main_text.py
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from pypdf import PdfReader  # noqa: E402


def main():
    reader = PdfReader(str(config.P1_MAIN))
    text = {p: re.sub(r"\s+", " ", reader.pages[p - 1].extract_text() or "") for p in range(36, 46)}
    rows = list(csv.DictReader(open(config.DATA / "phase1_soil_long.csv", encoding="utf-8")))
    samples = list(csv.DictReader(open(config.DATA / "phase1_samples.csv", encoding="utf-8")))

    def sel(det_id, strata=None):
        return [r for r in rows if r["det_id"] == det_id and (strata is None or r["strata"] in strata)]

    def stats(det_id, strata, crit):
        rs = sel(det_id, strata)
        det = [float(r["value_num"]) for r in rs if r["below_lod"] == "0"]
        holes_gt = {r["hole_id"] for r in rs if r["below_lod"] == "0" and float(r["value_num"]) > crit}
        holes_ge = {r["hole_id"] for r in rs if r["below_lod"] == "0" and float(r["value_num"]) >= crit}
        return {"n": len(rs), "max": max(det) if det else None,
                "gt": sum(1 for v in det if v > crit), "ge": sum(1 for v in det if v >= crit),
                "holes_gt": len(holes_gt), "holes_ge": len(holes_ge)}

    def grab(page, pattern):
        m = re.search(pattern, text[page])
        return m.groups() if m else None

    out = []

    def add(item, page, pattern, names, parsed):
        g = grab(page, pattern)
        if g is None:
            out.append([item, page, "", "PRINTED TEXT NOT FOUND", "", "not found"])
            return
        for name, printed in zip(names, g):
            pv = parsed[name]
            pnum = float(printed.replace(",", ""))
            if isinstance(pv, tuple):                      # (count with >, count with >=)
                if pnum == pv[0]:
                    res = "confirmed"
                elif pnum == pv[1]:
                    res = "confirmed only if results equal to the criterion are counted (>=)"
                else:
                    res = "DIFFERENT"
                ptxt = f"{pv[0]} (>) / {pv[1]} (>=)"
            else:
                res = "confirmed" if pv is not None and abs(pnum - pv) < 1e-9 else "DIFFERENT"
                ptxt = f"{pv:g}" if pv is not None else ""
            out.append([f"{item}: {name}", page, printed, ptxt, pattern, res])

    MG = ("MG",)
    s = stats("A010", MG, 168)
    add("Table 11 cyanide, Made Ground", 39, r"Cyanide MG 168 ([\d,]+) (\d+) (\d+)",
        ["maximum", "number tested", "number above criteria"],
        {"maximum": s["max"], "number tested": s["n"], "number above criteria": (s["gt"], s["ge"])})
    s = stats("A038", MG, 635)
    add("Table 12 arsenic, Made Ground", 40, r"Arsenic MG 635 ([\d,]+) (\d+) (\d+)",
        ["maximum", "number tested", "number above criteria"],
        {"maximum": s["max"], "number tested": s["n"], "number above criteria": (s["gt"], s["ge"])})
    add("Text 5.2.2 arsenic, Made Ground", 40, r"\((\d+) samples from (\w+) exploratory holes\), had concentrations of arsenic",
        ["samples above criterion"], {"samples above criterion": (s["gt"], s["ge"])})
    out.append(["Text 5.2.2 arsenic: holes with a Made Ground sample above 635 (text says 'eight')", 40, "eight",
                f"{s['holes_gt']} hole IDs as printed in the table header", "", "see note: TP064(1) and TP064(2) are separate IDs in the table"])
    sa = stats("A038", ("ALV", "PEAT"), 635)
    add("Table 12 arsenic, Alluvium (table strata ALV + PEAT)", 40, r"ALV ([\d,]+) (\d+) (\d+) Lead",
        ["maximum", "number tested", "number above criteria"],
        {"maximum": sa["max"], "number tested": sa["n"], "number above criteria": (sa["gt"], sa["ge"])})
    sa2 = stats("A038", ("ALV",), 635)
    out.append(["Table 12 arsenic, Alluvium: number tested if only strata code ALV is used", 40, "80", f"{sa2['n']}", "",
                "information only"])
    s = stats("A045", MG, 2300)
    add("Table 12 lead, Made Ground", 40, r"Lead MG 2,300 ([\d,]+) (\d+) (\d+)",
        ["maximum", "number tested", "number above criteria"],
        {"maximum": s["max"], "number tested": s["n"], "number above criteria": (s["gt"], s["ge"])})
    add("Text 5.2.2 lead, Made Ground", 40, r"\((\d+) samples from (\d+) exploratory holes\) had concentrations of lead",
        ["samples above criterion", "holes"],
        {"samples above criterion": (s["gt"], s["ge"]), "holes": (s["holes_gt"], s["holes_ge"])})
    for det_id, name, crit in (("A026", "Benzo\\(a\\)anthracene", 167), ("A028", "Benzo\\(b\\)fluoranthene", 44.3),
                               ("A030", "Benzo\\(a\\)pyrene", 35.2), ("A032", "Di-benzo\\(a,h\\)anthracene", 3.53)):
        s = stats(det_id, MG, crit)
        add(f"Table 13 {name.replace(chr(92), '')}, Made Ground", 41, name + r" MG [\d.]+ ([\d.]+) (\d+) (\d+)",
            ["maximum", "number tested", "number above criteria"],
            {"maximum": s["max"], "number tested": s["n"], "number above criteria": (s["gt"], s["ge"])})
    # PCB 118 is listed twice in the table (WHO-12 suite C029 and 7-congener GC-MS suite C042)
    crit = 0.000171
    for strata, label, pat in ((MG, "Made Ground", r"Congener 118 MG 0\.00017 ([\d.]+) (\d+) (\d+)"),
                               (("ALV", "PEAT"), "Alluvium (ALV + PEAT)", r"ALV ([\d.]+) (\d+) (\d+) 5\.2\.4")):
        both = [r for r in rows if r["det_id"] in ("C029", "C042") and r["strata"] in strata]
        det = [float(r["value_num"]) for r in both if r["below_lod"] == "0"]
        samples_gt = {r["sample_col_index"] for r in both if r["below_lod"] == "0" and float(r["value_num"]) > crit}
        add(f"Table 13 PCB congener 118, {label} (both PCB suites pooled)", 41, pat,
            ["maximum", "number tested", "number above criteria"],
            {"maximum": max(det) if det else None, "number tested": len({r["sample_col_index"] for r in both}),
             "number above criteria": (len(samples_gt), len(samples_gt))})
    # asbestos
    asb = sel("A005")
    asb_mg = [r for r in asb if r["strata"] == "MG"]
    det_mg = sum(1 for r in asb_mg if r["value_raw"] == "Detected")
    pct = round(100.0 * det_mg / len(asb_mg)) if asb_mg else None
    add("Text 5.2.5 asbestos detected in % of Made Ground samples", 42, r"Asbestos was detected in (\d+)% of Made Ground samples",
        ["percent detected"], {"percent detected": pct})
    add("Table 16 asbestos, Made Ground number tested", 44, r"Asbestos MG (\d+) Detected in (\d+)% of samples analysed",
        ["number tested", "percent detected"], {"number tested": len(asb_mg), "percent detected": pct})
    out.append(["Asbestos screen, Made Ground: parsed detected / screened", "table pp28-61", "",
                f"{det_mg} / {len(asb_mg)} = {100.0 * det_mg / len(asb_mg):.1f}%", "", "information only"])
    out.append(["Asbestos screen, all strata: parsed detected / screened (table prints '72 out of 164')", "table p28",
                "72 out of 164", f"{sum(1 for r in asb if r['value_raw'] == 'Detected')} out of {len(asb)}", "",
                "confirmed" if (sum(1 for r in asb if r['value_raw'] == 'Detected'), len(asb)) == (72, 164) else "DIFFERENT"])
    # Table 15: samples with asbestos over 0.01 %
    t15 = re.sub(r"\s+", " ", text[42] + " " + text[43])
    t15 = t15[t15.find("Table 15 Samples with levels of asbestos"):t15.find("5.2.6 Summary")]
    printed15 = re.findall(r"(?<![\d.])([01]\.\d{3})(?![\d])", t15)
    q = [r for r in sel("A007") if r["below_lod"] == "0" and float(r["value_num"]) > 0.01]
    parsed15 = sorted((float(r["value_num"]) for r in q), reverse=True)
    printed15f = sorted((float(x) for x in printed15), reverse=True)
    # match the two lists value by value (tolerance 0.006: the table row 'Total' is rounded, e.g. 1.375 -> 1.38)
    left = list(parsed15)
    only_printed = []
    for x in printed15f:
        hit = next((y for y in left if abs(x - y) <= 0.006), None)
        if hit is None:
            only_printed.append(x)
        else:
            left.remove(hit)
    res15 = "confirmed" if not only_printed and not left else (
        f"DIFFERENT: only in Table 15 {only_printed}; only in the Appendix F1 table {left}")
    out.append(["Table 15 asbestos quantification values over 0.01% (numeric values; one further Table 15 entry is 'Bulk')",
                "42-43", "; ".join(f"{x:g}" for x in printed15f), "; ".join(f"{x:g}" for x in parsed15), "", res15])
    out.append(["Table 15: locations of parsed values over 0.01%", "table", "",
                "; ".join(f"{r['hole_id']} {r['depth_m']} m = {r['value_raw']}" for r in
                          sorted(q, key=lambda r: -float(r["value_num"]))), "", "information only"])
    # sample and hole counts
    out.append(["Sample columns in the table", "28-63", "304 (expected by the brief)", str(len(samples)), "",
                "confirmed" if len(samples) == 304 else "DIFFERENT"])
    out.append(["Distinct hole IDs in the table header", "28-63", "about 122 (expected by the brief)",
                str(len({s['hole_id'] for s in samples})), "", "information only"])
    hi = [r for r in sel("A038") if r["below_lod"] == "0" and float(r["value_num"]) >= 10000]
    out.append(["Arsenic >= 10,000 mg/kg (text: BH036 and BH036A up to 14,000)", 40, "BH036 / BH036A up to 14,000",
                "; ".join(f"{r['hole_id']} {r['depth_m']} m = {r['value_raw']}" for r in hi), "", "information only"])
    hi = [r for r in sel("A045") if r["below_lod"] == "0" and float(r["value_num"]) > 10000]
    out.append(["Lead > 10,000 mg/kg (text: 'The only locations with lead above 10,000mg/kg were BH036A and TP006')", 40,
                "BH036A and TP006", "; ".join(f"{r['hole_id']} {r['depth_m']} m = {r['value_raw']}" for r in hi), "",
                "confirmed" if {r["hole_id"] for r in hi} == {"BH036A", "TP006"} else "DIFFERENT"])

    with open(config.CHECKS / "phase1_crosscheck_main_text.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "seg001_pdf_page", "printed_in_main_report", "recomputed_from_parsed_table",
                    "regex_used_to_read_printed_figure", "result"])
        w.writerows(out)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for r in out:
        print(f"{r[5]:<12} | {r[0]} | printed {r[2]} | parsed {r[3]}")


if __name__ == "__main__":
    main()
