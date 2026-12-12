"""Inventory of the drawing pages: mediabox, text-layer size, images, XObjects, content-stream operator counts.
Run: pythoncore-3.14 python.exe -I scripts/01_inspect_pages.py
"""
import sys, os, re, json
from pypdf import PdfReader
from pypdf.generic import ContentStream

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(os.path.dirname(ROOT), "01_资料/规划申请/21-00903-AOD_规划条件9a附件")
OUT = os.path.join(ROOT, "checks", "01_page_inventory.csv")

PAGES = (
    [("GCRA_InitialRemediationStrategy_Seg001.pdf", p) for p in range(94, 100)]
    + [("GCRA_InitialRemediationStrategy_Seg002.pdf", p) for p in range(1, 18)]
    + [("GCRA_InitialRemediationStrategy_Seg003.pdf", p) for p in range(1, 17)]
    + [("GCRA_InitialRemediationStrategy_Seg004.pdf", p) for p in list(range(1, 9)) + [66, 67]]
    + [("GCRA_InitialRemediationStrategy_Seg005.pdf", p) for p in range(1, 8)]
    + [("Phase2_GCRA_p0001-0100.pdf", p) for p in (41, 74, 76)]
    + [("255788_AdditionalGI_Buildings.pdf", p) for p in (6,)]
)

def describe(reader, pno):
    page = reader.pages[pno - 1]
    mb = [float(v) for v in page.mediabox]
    rot = page.get("/Rotate", 0)
    txt = page.extract_text() or ""
    ids = set(re.findall(r"\b(?:BH|TP|TT|WS|TR)\s?\d{2,3}[A-Z]?\b", txt))
    res = page.get("/Resources", {})
    xo = res.get("/XObject", {}) if res else {}
    imgs, forms = [], 0
    for k in xo:
        o = xo[k].get_object()
        if o.get("/Subtype") == "/Image":
            imgs.append(f"{o.get('/Width')}x{o.get('/Height')}")
        elif o.get("/Subtype") == "/Form":
            forms += 1
    cs = ContentStream(page.get_contents(), reader)
    ops = {}
    for operands, op in cs.operations:
        op = op.decode() if isinstance(op, bytes) else op
        ops[op] = ops.get(op, 0) + 1
    path_ops = sum(ops.get(k, 0) for k in ("m", "l", "c", "re", "v", "y"))
    return dict(mediabox=mb, rotate=rot, n_text_chars=len(txt), n_hole_ids_in_text=len(ids),
                images=";".join(imgs), n_form_xobjects=forms, n_ops=sum(ops.values()),
                n_path_ops=path_ops, n_Do=ops.get("Do", 0), n_Tj=ops.get("Tj", 0) + ops.get("TJ", 0),
                n_cm=ops.get("cm", 0))

rows = []
cache = {}
for fn, p in PAGES:
    if fn not in cache:
        cache[fn] = PdfReader(os.path.join(SRC, fn))
    d = describe(cache[fn], p)
    d = dict(file=fn, page=p, **d)
    rows.append(d)
    print(d)
import csv
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
