"""Coordinate tables that exist in the text layer, plus the marker-font glyph boxes.
 - work/tables/agi_table1_proposed.csv : Arup file note 268591-17 (255788_AdditionalGI_Buildings.pdf p3) Table 1.
   NOTE the IDs in this table are NOT the IDs printed on Drawing 1 of the same file note and NOT the as-built IDs;
   the rows are used as an unlabeled point set only.
 - work/tables/ds_table1_asbuilt.csv   : Delta-Simons factual report Table 1 (Phase2_GCRA_p0001-0100.pdf pp62-64).
 - work/tables/marker_glyph_boxes.json : bounding boxes of the glyphs used as point markers (from the embedded fonts).
Run with the pypdf interpreter:  python -I -X utf8 scripts/05_extract_tables.py
"""
import os, sys, re, csv, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdfwalk as W

OUT = os.path.join(W.ROOT, "work", "tables")
os.makedirs(OUT, exist_ok=True)

# ---- Arup proposed table
txt = W.reader("255788_AdditionalGI_Buildings.pdf").pages[2].extract_text()
rows = re.findall(r"^(BH\d{3})\s+(\d{6}(?:\.\d+)?)\s+(\d{6}(?:\.\d+)?)\s", txt, flags=re.M)
with open(os.path.join(OUT, "agi_table1_proposed.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["table_row_id", "easting", "northing", "source"])
    for r in rows:
        w.writerow(list(r) + ["255788_AdditionalGI_Buildings.pdf p3 Table 1 (text layer)"])
print("AGI Table 1 rows:", len(rows))

# ---- Delta-Simons as-built table
rd = W.reader("Phase2_GCRA_p0001-0100.pdf")
txt = "".join(rd.pages[p - 1].extract_text() for p in (62, 63, 64))
txt = txt[txt.index("Table 1: Schedule of completed exploratory holes"):txt.index("3.3 Ground Investigation Factual Data")]
# coordinate pairs run together without separators in the text layer ("182420.52549093.928"), so the northing
# decimals are matched lazily up to the next easting (54xxxx.) or a non-digit
tok = re.compile(r"(BH\d{3}[A-C]?)|(54[89]\d{3}(?:\.\d+?)?),\s*(182\d{3}(?:\.\d+?)?)(?=54[89]\d{3}[.,]|\D|$)")
pending, out = [], []
for m in tok.finditer(txt):
    if m.group(1):
        # IDs mentioned inside remarks ("within the footprint of BH068A", "vicinity of BH060") are not new rows
        ctx = txt[max(0, m.start() - 25):m.start()]
        if re.search(r"(footprint of|vicinity of)\s*$", ctx):
            continue
        pending.append(m.group(1))
    else:
        if pending:
            out.append((pending.pop(0), m.group(2), m.group(3)))
with open(os.path.join(OUT, "ds_table1_asbuilt.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["hole_id", "easting", "northing", "source"])
    for r in out:
        w.writerow(list(r) + ["Phase2_GCRA_p0001-0100.pdf pp62-64 Delta-Simons Table 1 (text layer)"])
print("Delta-Simons rows:", len(out), "unassigned IDs:", pending)
for r in out:
    print("  ", r)

# ---- glyph boxes of marker fonts (TrueType 'glyf' header), to locate the visual centre of a marker glyph
def glyph_box(fontfile, code):
    d = fontfile
    n = struct.unpack(">H", d[4:6])[0]
    tabs = {}
    for i in range(n):
        tag, cs, off, ln = struct.unpack(">4sIII", d[12 + 16 * i:28 + 16 * i])
        tabs[tag.decode("latin-1")] = (off, ln)
    upm = struct.unpack(">H", d[tabs["head"][0] + 18:tabs["head"][0] + 20])[0]
    locfmt = struct.unpack(">h", d[tabs["head"][0] + 50:tabs["head"][0] + 52])[0]
    co = tabs["cmap"][0]
    nt = struct.unpack(">H", d[co + 2:co + 4])[0]
    gid = None
    for i in range(nt):
        pid, eid, off = struct.unpack(">HHI", d[co + 4 + 8 * i:co + 12 + 8 * i])
        so = co + off
        fmt = struct.unpack(">H", d[so:so + 2])[0]
        if fmt == 0:
            g = d[so + 6 + code]
            gid = g if g else gid
        elif fmt == 4:
            segx2 = struct.unpack(">H", d[so + 6:so + 8])[0]; seg = segx2 // 2
            ends = struct.unpack(">%dH" % seg, d[so + 14:so + 14 + segx2])
            starts = struct.unpack(">%dH" % seg, d[so + 16 + segx2:so + 16 + 2 * segx2])
            deltas = struct.unpack(">%dh" % seg, d[so + 16 + 2 * segx2:so + 16 + 3 * segx2])
            ro_off = so + 16 + 3 * segx2
            ros = struct.unpack(">%dH" % seg, d[ro_off:ro_off + segx2])
            for c in (code, 0xF000 + code):   # symbol fonts map into the F0xx private range
                for k in range(seg):
                    if starts[k] <= c <= ends[k]:
                        if ros[k] == 0:
                            g = (c + deltas[k]) & 0xFFFF
                        else:
                            p = ro_off + 2 * k + ros[k] + 2 * (c - starts[k])
                            g = struct.unpack(">H", d[p:p + 2])[0]
                            g = (g + deltas[k]) & 0xFFFF if g else 0
                        if g:
                            gid = g
                        break
        elif fmt == 6:
            first, cnt = struct.unpack(">HH", d[so + 6:so + 10])
            if first <= code < first + cnt:
                g = struct.unpack(">H", d[so + 10 + 2 * (code - first):so + 12 + 2 * (code - first)])[0]
                gid = g if g else gid
    if gid is None:
        return None
    lo = tabs["loca"][0]
    if locfmt == 0:
        a, b = struct.unpack(">HH", d[lo + 2 * gid:lo + 2 * gid + 4]); a *= 2; b *= 2
    else:
        a, b = struct.unpack(">II", d[lo + 4 * gid:lo + 4 * gid + 8])
    if a == b:
        return dict(gid=gid, upm=upm, empty=True)
    g0 = tabs["glyf"][0] + a
    nc, x0, y0, x1, y1 = struct.unpack(">hhhhh", d[g0:g0 + 10])
    return dict(gid=gid, upm=upm, bbox=[x0, y0, x1, y1], centre_em=[(x0 + x1) / 2 / upm, (y0 + y1) / 2 / upm])

res = {}
for fn, pno in (("255788_AdditionalGI_Buildings.pdf", 6), ("GCRA_InitialRemediationStrategy_Seg002.pdf", 3)):
    fonts = W.reader(fn).pages[pno - 1]["/Resources"]["/Font"]
    for name, code in (("/ESRIDefaultMarker", 33), ("/ESRIEnviroHazardAnalysis", 65)):
        if name not in fonts:
            continue
        fd = fonts[name].get_object()["/FontDescriptor"].get_object()
        ff = fd["/FontFile2"].get_object().get_data()
        try:
            res[f"{fn} p{pno} {name} char {code}"] = glyph_box(ff, code)
        except Exception as e:
            res[f"{fn} p{pno} {name} char {code}"] = dict(error=repr(e))
json.dump(res, open(os.path.join(OUT, "marker_glyph_boxes.json"), "w"), indent=1)
for k, v in res.items():
    print(k, v)
