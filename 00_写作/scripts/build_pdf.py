"""Typeset CDRF2027_Abstract_Barking_Reach.md and embed vector PDF figures losslessly.

Run (from 00_写作/): python -X utf8 -B scripts/build_pdf.py [preview_dir]
"""
from io import BytesIO
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape

import fitz
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

HERE = Path(__file__).resolve().parent
OUT_ROOT = HERE.parent
STEM = OUT_ROOT / "CDRF2027_Abstract_Barking_Reach"
BARE_DIR = OUT_ROOT / "figures" / "en"

md = STEM.with_suffix(".md").read_text(encoding="utf-8")
title = md.splitlines()[0][2:].strip()
sections = [part.split("\n", 1)[1].strip().split("\n\n") for part in md.split("## ")[1:]]
body, keys, caps, refs = sections

# ---- Automated quality, citation & numerical assertions ----
assert len(body) == 5, f"Expected 5 abstract paragraphs, got {len(body)}"
assert len(caps) == 3, f"Expected 3 figure captions, got {len(caps)}"
assert len(refs) == 6, f"Expected 6 references, got {len(refs)}"

body_text = " ".join(body)
abs_words = len(body_text.split())
counts = [len(" ".join(p).split()) for p in ([title], body, keys, caps, refs)]
total_words = sum(counts)
print(f"Word counts [title, abstract, keywords, captions, refs] = {counts}, total = {total_words}")
assert 420 <= abs_words <= 475, f"Abstract word count {abs_words} outside target range"
assert 580 <= total_words <= 625, f"Total submission word count {total_words} deviates from ~600-word official guideline"
assert "material" in body_text.lower(), "Core conference theme term 'material' missing from abstract body"
assert "whole-column" not in md.lower(), "Term 'whole-column' mismatches figure label 'All depths'"

# Verify zero banned patterns, zero 'we', zero asbestos detour, and 1-to-1 inline citations
assert "—" not in md and "——" not in md, "Em-dash found in Markdown"
assert re.search(r"\bwe\b", body_text, flags=re.IGNORECASE) is None, "First-person 'we' found in body"
for banned in ("leverage", "showcase", "pivotal", "crucial", "paradigm", "holistic", "delve",
               "without preset weights", "asbestos", "Random forest", "Rule-based CA", "ROC-AUC"):
    assert banned.lower() not in md.lower(), f"Banned or deferred term '{banned}' found in Markdown"

for cite_tok in ("2019", "2021", "2022", "CL:AIRE, 2014", "Mordvintsev et al., 2020", "Butler et al., 2026"):
    assert cite_tok in body_text, f"Reference '{cite_tok}' missing inline citation in abstract body"

for num_tok in ("208", "133", "17.07 ha", "102,420 m³", "69.2%", "18/26", "14.0%", "6/43",
                "10.0%", "11.1%", "27%", "11%", "0.62", "0.23", "213", "0.53 ha",
                "10.50 ha", "62,970 m³", "14.33 ha", "85,961 m³", "5.64 ha"):
    assert num_tok in md, f"Required verified number '{num_tok}' missing from Markdown"

# ---- Typography registration ----
for code, fname in [("T", "times"), ("B", "timesbd"), ("I", "timesi")]:
    pdfmetrics.registerFont(TTFont(code, f"C:/Windows/Fonts/{fname}.ttf"))
pdfmetrics.registerFontFamily("T", normal="T", bold="B", italic="I", boldItalic="B")

W_PT, H_PT = A4
MARGIN_X = 54.0
TW = W_PT - 2.0 * MARGIN_X

buf = BytesIO()
c = Canvas(buf, pagesize=A4)
c.setTitle(title)
c.setSubject("DigitalFUTURES CDRF 2027 Abstract Submission — Matter Intelligence")
c.setAuthor("")


def par(y, s, sz=11.5, lh=15.0, font="T", indent=0.0, colour="#1a1a1a", align=0):
    style = ParagraphStyle(
        "p",
        fontName=font,
        fontSize=sz,
        leading=lh,
        leftIndent=indent,
        firstLineIndent=-indent,
        textColor=colour,
        alignment=align,
    )
    s = escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)
    s = re.sub(r"(\d) (mm|m³|m|ha)\b", r"\1&nbsp;\2", s)
    p = Paragraph(s, style)
    _, hh = p.wrap(TW, H_PT)
    p.drawOn(c, MARGIN_X, H_PT - y - hh)
    return y + hh


def finish_page(page_num):
    c.setFillColorRGB(0.32, 0.32, 0.32)
    c.setFont("T", 9.0)
    c.drawCentredString(W_PT / 2.0, 30.0, str(page_num))
    c.showPage()


# ---- Page 1: Title, Abstract, Keywords ----
y = par(49.0, "DigitalFUTURES CDRF 2027 · Conference theme: *Matter Intelligence* · Abstract submission",
        sz=9.4, lh=12.0, colour="#555555") + 11.0
y = par(y, title, sz=16.2, lh=20.0, font="B") + 13.0
y = par(y, "Abstract", sz=12.0, lh=15.0, font="B") + 5.5
for p_txt in body:
    y = par(y, p_txt, sz=11.5, lh=15.0, align=4) + 7.2
y = par(y + 4.5, "Keywords", sz=12.0, lh=15.0, font="B") + 3.5
y = par(y, keys[0], sz=11.2, lh=14.2)
print(f"Page 1 ends at y = {y:.1f} / {H_PT:.1f} pt")
assert y < H_PT - 50.0, f"Page 1 overflow risk: y={y}"
finish_page(1)

# ---- Pages 2–4: References + Vector Figures 1–3 ----
y = par(48.0, "References", sz=12.0, lh=15.0, font="B") + 6.0
for r_txt in refs:
    y = par(y, r_txt, sz=10.0, lh=12.8, indent=14.0) + 3.4
y = par(y + 10.0, "Figures", sz=12.0, lh=15.0, font="B") + 9.0

fig_files = [
    BARE_DIR / "Figure1_material_regimes.pdf",
    BARE_DIR / "Figure2_rdnca_completion.pdf",
    BARE_DIR / "Figure3_earthwork_design.pdf",
]

insets = []
for idx, fpath in enumerate(fig_files):
    assert fpath.exists(), f"Missing vector figure: {fpath}"
    if idx > 0:
        y = 52.0
    fdoc = fitz.open(str(fpath))
    q = fdoc[0].rect
    max_h = H_PT - 90.0 - y
    scale = min(TW / q.width, max_h / q.height)
    x0 = (W_PT - q.width * scale) / 2.0
    rect = fitz.Rect(x0, y, W_PT - x0, y + q.height * scale)
    insets.append((fdoc, rect))
    end_y = par(rect.y1 + 8.5, caps[idx], sz=10.4, lh=13.5)
    print(f"Page {idx + 2} (Figure {idx + 1}): scale={scale:.4f} (tw_scale={TW / q.width:.4f}), end_y={end_y:.1f} pt")
    assert end_y < H_PT - 45.0, f"Page {idx + 2} overflow: end_y={end_y}"
    finish_page(idx + 2)

c.save()

doc = fitz.open(stream=buf.getvalue(), filetype="pdf")
assert len(doc) == 4, f"Expected 4 pages, got {len(doc)}"
for idx, (fdoc, rect) in enumerate(insets):
    doc[idx + 1].show_pdf_page(rect, fdoc, 0)

out_pdf = STEM.with_suffix(".pdf")
doc.save(str(out_pdf), garbage=4, deflate=True)
print(f"Saved submission PDF: {out_pdf} ({len(doc)} pages)")

if len(sys.argv) > 1:
    prev_dir = Path(sys.argv[1])
    prev_dir.mkdir(parents=True, exist_ok=True)
    for pno in range(len(doc)):
        pix = doc[pno].get_pixmap(dpi=220, alpha=False)
        p_out = prev_dir / f"page_{pno + 1}.png"
        pix.save(str(p_out))
        print(f"Rendered preview: {p_out}")

doc.close()
