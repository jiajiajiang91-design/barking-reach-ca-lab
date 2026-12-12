"""Category 4 Screening Levels (C4SL): read the values and their conditions from the three
SP1010 documents, at run time, with document + PDF page + the quoted text.

Documents (config.C4SL_*):
  POLICY   Defra, Policy Companion Document, cover date 'December 2014' - table
           'Final Category 4 Screening Levels' (PDF page 13). This is the only one of the three
           that prints FINAL C4SLs.
  ERRATUM  CL:AIRE, Erratum (December 2014) - corrections to provisional C4SLs (pC4SL) in the
           main report appendices C-H (the appendices themselves are not in the folder).
  MAIN     CL:AIRE, Final Project Report (Revision 2), 24 September 2014 - methodology and
           land-use definitions; states that it gives no final C4SLs.

Quoted text is the PDF text layer with runs of white space collapsed to one space; nothing else
is altered. Every regular expression must match, otherwise the script stops.

Outputs: data/c4sl_values.csv, data/c4sl_conditions.csv
Usage  : python.exe -I 07_c4sl_values.py
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from pypdf import PdfReader  # noqa: E402


def pages(pdf):
    r = PdfReader(str(pdf))
    return {i + 1: re.sub(r"\s+", " ", p.extract_text() or "").strip() for i, p in enumerate(r.pages)}


def find(pg, pattern, flags=0):
    """-> (page, match) for the first page on which pattern matches; stop if none."""
    for p in sorted(pg):
        m = re.search(pattern, pg[p], flags)
        if m:
            return p, m
    raise SystemExit(f"pattern not found: {pattern}")


def main():
    pol, err, mainr = pages(config.C4SL_POLICY), pages(config.C4SL_ERRATUM), pages(config.C4SL_MAIN)
    values, cond = [], []
    POL, ERR, MAIN = config.C4SL_POLICY.name, config.C4SL_ERRATUM.name, config.C4SL_MAIN.name

    # ---------- final C4SLs: Policy Companion Document table ----------
    p_hdr, m_hdr = find(pol, r"Final Category 4 Screening Levels based on the risk management decisions outlined above9? "
                             r"Substance (Residential \(with home- grown produce\)) (Residential \(without home- grown produce\)) "
                             r"(Allotments) (Commercial) (Public Open Space 1) (Public Open Space 2)")
    cols = [g for g in m_hdr.groups()]
    land = {"Commercial": "commercial", "Public Open Space 1": "POSresi", "Public Open Space 2": "POSpark",
            "Residential (with home- grown produce)": "residential with home-grown produce",
            "Residential (without home- grown produce)": "residential without home-grown produce",
            "Allotments": "allotments"}
    num = r"([\d.]+) ?mg/kg"
    for subst in ("Arsenic", "Benzene", "Benzo(a)pyrene", "Cadmium", "Chromium VI", "Lead"):
        pat = re.escape(subst) + " " + " ".join([num] * 6)
        m = re.search(pat, pol[p_hdr])
        if not m:
            raise SystemExit(f"policy table row not found: {subst}")
        for col, v in zip(cols, m.groups()):
            lu = land[col]
            values.append([subst, lu, col, v, "mg/kg", "final C4SL", POL, p_hdr, m.group(0),
                           "yes" if lu in ("commercial", "POSresi", "POSpark") else "no", ""])
    p, m = find(pol, r"This table should be read in conjunction with the Final C4SL R&D report\.")
    cond.append(["table note", POL, p, m.group(0), ""])
    p, m = find(pol, r"9 The C4SLs in this table apply to the standard land-uses .*? vary significantly f ?rom these assumed characteristics\.")
    cond.append(["soil type and SOM assumption; limits of use", POL, p, m.group(0),
                 "SOM stated: 6 % (sandy loam). The Arup GAC in the screening table were derived for 1 % SOM "
                 "(Phase 2 main text, PDF page 21)."])
    p, m = find(pol, r"SP1010: Development of Category 4 Screening Levels for Assessment of Land Affected by Contamination . Policy Companion Document December 2014")
    cond.append(["document date", POL, p, m.group(0), "cover date"])
    p, m = find(pol, r"The project specification also required Category 4 Screening Levels to be derived for different land uses: .*? two alternative types of Public Open Space\.")
    cond.append(["land uses", POL, p, m.group(0),
                 "The policy table heads the two columns 'Public Open Space 1' and 'Public Open Space 2' and does not "
                 "itself use the names POSresi / POSpark."])

    # ---------- erratum ----------
    def erratum(subst, land_use, vtype, pattern, value, used, note):
        p, m = find(err, pattern)
        values.append([subst, land_use, "", value, "mg/kg", vtype, ERR, p, m.group(0), used, note])

    erratum("Arsenic", "POSpark", "pC4SL correction (Appendix C Table 4.1 / 4.5)",
            r"Table 4\.1: pC4SLs for POSpark should be 170 mg/kg not 168 mg/kg \(two significant figures\)\.", "170", "no",
            "agrees with policy table 'Public Open Space 2' arsenic = 170 -> supports POS2 = POSpark")
    erratum("Benzene", "POSpark", "pC4SL correction, exposure changes only (Appendix D Table 4.1)",
            r"Section 4\.1 \(Table 4\.1\): pC4SL for POSpark exposure changes only should be 110 mg/kg not 113 mg/kg \(two significant figures\)\.",
            "110", "no", "not the final-type value: final C4SLs use changes to both toxicology and exposure (policy para 37)")
    erratum("Benzo(a)pyrene", "commercial", "pC4SL correction (Appendix E Table 4.1 / 4.5)",
            r"Table 4\.1 and Table 4\.5: pC4SLs for commercial should be 77 mg\.kg- ?1 and not 76 mg\.kg- ?1 as reported\.", "77", "no",
            "agrees with policy table commercial benzo(a)pyrene = 77")
    erratum("Cadmium", "POSpark", "pC4SL correction, exposure changes only (Appendix F Table 4.1)",
            r"Section 4\.1 \(Table 4\.1\): pC4SL for POSpark exposure changes only should be 560 mg/kg not 555 mg/kg\.", "560", "no",
            "not the final-type value (policy table POS2 cadmium = 880)")
    erratum("Cadmium", "commercial", "pC4SL correction, changes to LLTC only (Appendix F Table 4.1)",
            r"pC4SL for commercial with changes to LLTC should be 420 mg/kg, not 417 mg/kg\.", "420", "no",
            "not the final-type value (policy table commercial cadmium = 410)")
    erratum("Chromium VI", "POSresi", "pC4SL correction, changes in exposure and LLTC (Appendix G Table 4.1)",
            r"Table 4\.1\. POSresi \(with changes in exposure and LLTC\) should be 21 mg\.kg- ?1, not 23 mg\.kg- ?1\.", "21", "no",
            "agrees with policy table 'Public Open Space 1' chromium VI = 21 -> supports POS1 = POSresi")
    erratum("Lead", "commercial", "pC4SL correction for three LLTC options (Appendix H Table 4.1)",
            r"Section 4\.1 \(Table 4\.1\): pC4SL for commercial with LLTC of 0\.57 ug/kg/d should be 2200 mg/kg not 2160 mg/kg; "
            r"for LLTC of 0\.63 ug/kg/d should be 2300 mg/kg not 2330 mg/kg and for LLTC of 0\.89 ug/kg/d should be 2700 mg/kg not 2690 mg/kg\.",
            "2200 / 2300 / 2700", "no", "policy table commercial lead = 2300")
    for s in ("arsenic", "benzo\\(a\\)pyrene", "cadmium", "hexavalent chromium", "lead"):
        p, m = find(err, r"Important Note: The SP1010 Policy Companion Document has been updated to reflect the amendments to the pC4SL for " + s)
        cond.append([f"erratum: policy document updated ({s.replace(chr(92), '')})", ERR, p, m.group(0), ""])
    p, m = find(err, r"Development of Category 4 Screening Levels for Assessment of Land Affected by Contamination . SP1010 Erratum \(December 2014\)")
    cond.append(["document date", ERR, p, m.group(0), ""])

    # ---------- main report ----------
    p, m = find(mainr, r"Final Project Report \(Revision 2\) FINAL .*? 24th September 2014")
    cond.append(["document date", MAIN, p, m.group(0), ""])
    p, m = find(mainr, r"At the request of the Steering Group, this report stops short of providing .final C4SLs. for any substances "
                       r"but, instead, present ?s . ?provisional. values for certain test substances upon which finalised C4SLs could be based\.")
    cond.append(["no final C4SL values in the main report", MAIN, p, m.group(0),
                 "provisional values (pC4SL) are in appendices C-H, which are not among the source files"])
    p, m = find(mainr, r"In the interim methodology report and second Stakeholder Workshop it was proposed to develop C4SLs for two types of POS: "
                       r".*?\(POSresi\); and .*?\(POSpark\)\.")
    cond.append(["definition of the two public open space land uses", MAIN, p, m.group(0),
                 "order: POSresi first, POSpark second"])
    p, m = find(mainr, r"POSresi is considered to generally be a predominantly grassed area of up to 500 m ?2 \(0\.05 ha\) and a "
                       r"considerable proportion of this \(up to 50%\) may be bare soil ?\.")
    cond.append(["POSresi site characteristics", MAIN, p, m.group(0), ""])
    p, m = find(mainr, r"In modelling for POSpark, a public park is considered to be a relatively large area \(>0\.5 ha\) of "
                       r"predominantly grassed open space with no more than 25% of exposed soil\.")
    cond.append(["POSpark site characteristics", MAIN, p, m.group(0), ""])
    n = 0
    last_table = ""
    for p in sorted(mainr):
        # the table a line belongs to = the last 'Table 3.x:' caption printed before it (tables run over pages)
        events = [(m.start(), "cap", m.group(0)) for m in re.finditer(r"Table 3\.\d: ?POS ?(?:resi|park)[^.]{0,80}", mainr[p])]
        events += [(m.start(), "som", m.group(0)) for m in re.finditer(r"Soil organic matter 6% CLEA default", mainr[p])]
        for _pos, kind, txt in sorted(events):
            if kind == "cap":
                last_table = txt
            else:
                n += 1
                cond.append(["SOM assumption in the land-use parameter table", MAIN, p, txt,
                             f"last table caption printed before this line: '{last_table.strip()}'"])
    if n != 2:
        raise SystemExit(f"expected 2 SOM lines in the main report, found {n}")
    p, m = find(mainr, r"Surrogate marker approach\. The pC4SLs are based on BaP used as a surrogate marker for the risk from the "
                       r"typically analysed genotoxic PAHs\. As such the assumption is made that the ratio of soil concentration to "
                       r"exposure from BaP is a reasonable surrogate for this ratio for the other genotoxic PAHs\.")
    cond.append(["benzo(a)pyrene as surrogate marker for PAH", MAIN, p, m.group(0),
                 "Appendix E ('Provisional C4SLs for Benzo(a)pyrene as a Surrogate Marker for PAHs') is not among the source "
                 "files, so any further condition stated there (e.g. on the PAH profile) could not be read."])
    p, m = find(mainr, r"Appendix E Provisional C4SLs for Benzo\(a\)pyrene as a Surrogate Marker for PAHs")
    cond.append(["title of Appendix E", MAIN, p, m.group(0), ""])
    p, m = find(mainr, r"This potential for risks arising from acute exposure may be of particular concern for C4SLs derived for the "
                       r"commercial and park-type publi ?c open space \(POS ?park\) land- ?uses, as these C4SLs can be relatively high for "
                       r"some contaminants and they could pose an acute risk to young children who are assumed to be the critical receptors\.")
    cond.append(["caution on acute risk for commercial and POSpark values", MAIN, p, m.group(0), ""])
    p, m = find(mainr, r"An interim version of the methodology was published by Defra in February 2013 .*? as detailed in the associated Erratum\.")
    cond.append(["publication history", MAIN, p, m.group(0), ""])

    with open(config.DATA / "c4sl_values.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["substance", "land_use", "column_heading_as_printed", "value", "unit", "value_type", "document",
                    "pdf_page", "quoted_text", "used_in_exceedance_count", "note"])
        w.writerows(values)
    with open(config.DATA / "c4sl_conditions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["topic", "document", "pdf_page", "quoted_text", "note"])
        w.writerows(cond)

    # ---------- agreement between documents ----------
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    final = {(v[0], v[1]): v[3] for v in values if v[5] == "final C4SL"}
    print("final C4SLs (policy companion document, PDF page %d):" % p_hdr)
    for s in ("Arsenic", "Benzene", "Benzo(a)pyrene", "Cadmium", "Chromium VI", "Lead"):
        print(f"  {s}: commercial {final[(s, 'commercial')]}, POSresi (POS 1) {final[(s, 'POSresi')]}, "
              f"POSpark (POS 2) {final[(s, 'POSpark')]} mg/kg")
    print("erratum entries that concern the same quantity as a final C4SL:")
    for v in values:
        if v[6] == ERR and "final-type" not in v[10]:
            same = final.get((v[0], v[1]))
            print(f"  {v[0]} {v[1]}: erratum {v[3]} / policy {same} -> "
                  f"{'agree' if same in v[3].split(' / ') else 'DISAGREE'}")
    print(f"values written: {len(values)}; conditions written: {len(cond)}")


if __name__ == "__main__":
    main()
