"""Build the CDRF 2027 abstract PDF from 摘要.md (English part: title, abstract, keywords, figures, references).

Text is read from 摘要.md and not retyped here, so the PDF always matches that file.
Run: C:/Users/jiang/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8 -B build_abstract_pdf.py
Output: CDRF2027_Abstract_Barking_Reach.pdf (same folder)
"""
import os
import re
from io import BytesIO
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "摘要.md")
OUT = os.path.join(HERE, "CDRF2027_Abstract_Barking_Reach.pdf")

FONTS = "C:/Windows/Fonts/"
for name, f in (("TNR", "times.ttf"), ("TNR-B", "timesbd.ttf"), ("TNR-I", "timesi.ttf"), ("TNR-BI", "timesbi.ttf")):
    pdfmetrics.registerFont(TTFont(name, FONTS + f))
pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-B", italic="TNR-I", boldItalic="TNR-BI")


def section(lines, head, stop):
    i = next(k for k, x in enumerate(lines) if x.strip() == head)
    out = []
    for x in lines[i + 1:]:
        if x.startswith(stop):
            break
        if x.strip():
            out.append(x.strip())
    return out


def markup(t):
    t = escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    return t


L = open(SRC, encoding="utf-8").read().split("\n")
title = section(L, "## Title", "## ")[0]
paras = section(L, "## Abstract", "## ")
keywords = section(L, "## Keywords", "## ")[0]
refs = [x[2:] for x in section(L, "## References", "---") if x.startswith("- ")]
figs = []
for x in L:
    m = re.match(r"^\| Figure (\d) \| `([^`]+)` \| (\*\*Figure \d\.\*\* .+?) \| .+\|$", x)
    if m:
        figs.append((os.path.join(ROOT, m.group(2)), m.group(3)))
assert len(paras) == 5 and len(figs) == 3 and len(refs) >= 5, (len(paras), len(figs), len(refs))
words = sum(len(p.replace("*", "").split()) for p in paras)

INK = "#1a1a1a"
st = dict(
    venue=ParagraphStyle("venue", fontName="TNR", fontSize=9, leading=12, textColor="#555555", spaceAfter=10),
    title=ParagraphStyle("title", fontName="TNR-B", fontSize=16, leading=20, textColor=INK, spaceAfter=12, alignment=TA_LEFT),
    head=ParagraphStyle("head", fontName="TNR-B", fontSize=11, leading=14, textColor=INK, spaceBefore=8, spaceAfter=4),
    body=ParagraphStyle("body", fontName="TNR", fontSize=10.2, leading=13.1, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5),
    cap=ParagraphStyle("cap", fontName="TNR", fontSize=9.5, leading=12.4, textColor=INK, alignment=TA_JUSTIFY, spaceBefore=5, spaceAfter=10),
    ref=ParagraphStyle("ref", fontName="TNR", fontSize=9.5, leading=12.6, textColor=INK, leftIndent=12, firstLineIndent=-12, spaceAfter=3.5),
)

MARGIN = 20 * mm
TW = A4[0] - 2 * MARGIN
TH = A4[1] - 2 * MARGIN


def figure(path, caption, max_h):
    im = PILImage.open(path).convert("RGBA")
    flat = PILImage.new("RGB", im.size, "white")
    flat.paste(im, mask=im.split()[3])
    buf = BytesIO()
    flat.save(buf, "PNG", dpi=(300, 300))
    buf.seek(0)
    w, h = im.size
    s = min(TW / w, max_h / h)
    img = Image(buf, width=w * s, height=h * s)
    img.hAlign = "CENTER"
    return KeepTogether([img, Paragraph(markup(caption), st["cap"])])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("TNR", 9)
    canvas.setFillColor("#555555")
    canvas.drawCentredString(A4[0] / 2, 11 * mm, "%d" % doc.page)
    canvas.restoreState()


story = [
    Paragraph("DigitalFUTURES CDRF 2027 · Conference theme: <i>Matter Intelligence</i> · Abstract submission", st["venue"]),
    Paragraph(markup(title), st["title"]),
    Paragraph("Abstract", st["head"]),
]
story += [Paragraph(markup(p), st["body"]) for p in paras]
story += [Paragraph("Keywords", st["head"]), Paragraph(markup(keywords), st["body"]), PageBreak()]
story.append(Paragraph("References", st["head"]))
story += [Paragraph(markup(r), st["ref"]) for r in refs]
story += [Spacer(1, 8), Paragraph("Figures", st["head"]), Spacer(1, 2)]
story.append(figure(*figs[0], max_h=148 * mm))
story.append(PageBreak())
story.append(figure(*figs[1], max_h=TH - 26 * mm))
story.append(PageBreak())
story.append(figure(*figs[2], max_h=TH - 26 * mm))

doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN,
                        title=title, subject="CDRF 2027 abstract submission")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, "| abstract words:", words, "| figures:", len(figs), "| references:", len(refs))
