"""Transcribe the Environment Agency options appraisal matrix into a table.

Source: Environment Agency, Options appraisal matrix, version 1, 24 May 2019 (published with Land contamination
risk management, stage 2), file 01_资料/文献/EA2019_Remediation_Option_Applicability_Matrix.ods,
https://assets.publishing.service.gov.uk/media/5ce411a7ed915d2480cf132d/Options_appraisal_matrix.ods
One sheet per contaminant group; each sheet lists the remediation options the matrix gives for that group and
the media they apply to (S soils, made ground and sediments; W groundwater and surface water).

Output: data/ea_matrix_options.csv (one row per group and option). Nothing is added to or removed from the source.
Run: D:/anaconda3/python.exe -X utf8 -I scripts/00_read_ea_matrix.py
"""
import os
import re
import zipfile
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
SRC = os.path.join(BASE, "01_资料/文献", "EA2019_Remediation_Option_Applicability_Matrix.ods")
METHODS = ("Civil engineering", "Biological", "Chemical", "Physical", "Stabilisation and solidification", "Thermal")

x = zipfile.ZipFile(SRC).read("content.xml").decode("utf-8")
rows = []
for name, body in re.findall(r'<table:table table:name="([^"]*)"(.*?)</table:table>', x, flags=re.S):
    for r in re.findall(r"<table:table-row.*?</table:table-row>", body, flags=re.S):
        c = [re.sub(r"<[^>]+>", "", b).strip() for b in re.findall(r"<text:p[^>]*>(.*?)</text:p>", r, flags=re.S)]
        c = [t for t in c if t]
        if len(c) >= 3 and c[0] in METHODS:
            note = c[3] if len(c) > 3 and c[3].startswith("Pre-treatment") else ""
            rows.append(dict(group=name.replace("_", " "), method=c[0], option=c[1], media=c[2], note=note))
M = pd.DataFrame(rows)
M.to_csv(os.path.join(ROOT, "data", "ea_matrix_options.csv"), index=False)
print("groups:", M.group.nunique(), "; rows:", len(M))
soil = M[M.media.str.contains("S")]
for g, t in soil.groupby("group", sort=False):
    print("%-30s soil options %2d; biological: %s" % (g, len(t), "; ".join(t[t.method == "Biological"].option) or "none"))
