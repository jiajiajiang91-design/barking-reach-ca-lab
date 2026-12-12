"""Dump the text layer of the report pages used for the checks (zone statements, groundwater dip table).
Output: work/text/<file>_p<page>.txt   Run with the pypdf interpreter:  python -I -X utf8 scripts/06_extract_report_text.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdfwalk as W
OUT = os.path.join(W.ROOT, "work", "text"); os.makedirs(OUT, exist_ok=True)
JOBS = [("GCRA_InitialRemediationStrategy_Seg001.pdf", range(1, 94)),
        ("GCRA_InitialRemediationStrategy_Seg004.pdf", range(9, 66))]
for fn, pages in JOBS:
    rd = W.reader(fn)
    for p in pages:
        t = rd.pages[p - 1].extract_text() or ""
        with open(os.path.join(OUT, f"{fn[:-4]}_p{p:03d}.txt"), "w", encoding="utf-8") as f:
            f.write(t)
print("done")
