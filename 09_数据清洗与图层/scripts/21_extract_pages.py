"""21  Dump the drawing pages straight from the PDF content streams (no rendering, no resampling).

For every page listed in PAGES:
  checks/drawings_work/vector/<tag>.json   text runs and painted paths in page points (origin bottom-left)
  checks/drawings_work/images/<tag>/       embedded image XObjects (raw JPEG bytes, raw Flate samples, or the
                                           raw CCITT Group 4 stream) + placements.json
Uses the content-stream walker of 03_孔位定位核实/scripts/pdfwalk.py (read only).

Run with the interpreter that has pypdf:
  C:/Users/jiang/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8 -I scripts/21_extract_pages.py
"""
import os, sys, json, struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(BASE, "03_孔位定位核实", "scripts"))
import pdfwalk as W  # noqa: E402

W.SRC = os.path.join(BASE, "01_资料/规划申请/20-01094-FULL_规划申请附件")
WORK = os.path.join(ROOT, "checks", "drawings_work")

PAGES = [
    ("D03", "PRA_002.pdf", 1), ("D04", "PRA_002.pdf", 2), ("D05", "PRA_002.pdf", 3), ("D06", "PRA_002.pdf", 4),
    ("D07", "PRA_003.pdf", 1), ("D08", "PRA_003.pdf", 2), ("D09", "PRA_003.pdf", 3), ("D10", "PRA_003.pdf", 4),
    ("BB16", "PRA_012.pdf", 16), ("BB17", "PRA_012.pdf", 17), ("BB18", "PRA_012.pdf", 18), ("BB19", "PRA_012.pdf", 19),
]
R = lambda v: round(float(v), 3)


def ccitt_tiff(data, w, h, k, black_is_1):
    """Wrap a raw CCITT G3/G4 stream in a minimal single-strip TIFF so that PIL can decode it."""
    comp = 4 if k < 0 else 3
    photometric = 0          # WhiteIsZero: CCITT decoders emit 0 for white runs
    tags = [(256, 4, 1, w), (257, 4, 1, h), (258, 3, 1, 1), (259, 3, 1, comp), (262, 3, 1, photometric),
            (273, 4, 1, 8 + 2 + 12 * 9 + 4), (277, 3, 1, 1), (278, 4, 1, h), (279, 4, 1, len(data))]
    out = b"II*\x00" + struct.pack("<I", 8) + struct.pack("<H", len(tags))
    for t, typ, n, v in tags:
        out += struct.pack("<HHI", t, typ, n) + (struct.pack("<I", v) if typ == 4 else struct.pack("<HH", v, 0))
    out += struct.pack("<I", 0)
    return out + data


def dump_images(tag, fn, pno):
    d = os.path.join(WORK, "images", tag)
    os.makedirs(d, exist_ok=True)
    rd = W.reader(fn)
    page = rd.pages[pno - 1]
    xo = page["/Resources"].get("/XObject", {})
    recs = []
    for ev in W.walk(fn, pno, into_forms=False):
        if ev["kind"] != "xobj" or ev["subtype"] != "/Image":
            continue
        o = xo[ev["name"]].get_object()
        flt = o.get("/Filter")
        flt = [str(f) for f in flt] if isinstance(flt, list) else [str(flt)]
        cs = o.get("/ColorSpace")
        rec = dict(name=ev["name"].strip("/"), ctm=list(ev["ctm"]), w=ev["w"], h=ev["h"], filter=flt,
                   bpc=int(o.get("/BitsPerComponent", 8)), seq=ev["seq"], colorspace=str(cs))
        if flt == ["/DCTDecode"]:
            data = o._data
            rec["file"] = rec["name"] + ".jpg"
        elif flt == ["/CCITTFaxDecode"]:
            dp = o.get("/DecodeParms")
            dp = dp.get_object() if hasattr(dp, "get_object") else dp
            k = int(dp.get("/K", 0)); bi1 = bool(dp.get("/BlackIs1", False))
            rec["decodeparms"] = {str(a): str(b) for a, b in dp.items()}
            data = o._data                        # raw Group 4 stream, decoded by scripts/ccitt.py
            rec["file"] = rec["name"] + ".g4"
            rec["k"] = k; rec["black_is_1"] = bi1
            rec["tif"] = rec["name"] + ".tif"     # same stream in a TIFF wrapper, for cross-checks with other decoders
            with open(os.path.join(d, rec["tif"]), "wb") as f:
                f.write(ccitt_tiff(o._data, int(dp.get("/Columns", ev["w"])), int(dp.get("/Rows", ev["h"])), k, bi1))
        else:
            data = o.get_data()
            rec["file"] = rec["name"] + ".raw"
        with open(os.path.join(d, rec["file"]), "wb") as f:
            f.write(data)
        recs.append(rec)
    mb = [float(v) for v in page.mediabox]
    with open(os.path.join(d, "placements.json"), "w", encoding="utf-8") as f:
        json.dump(dict(tag=tag, file=fn, page=pno, mediabox=mb, rotate=int(page.get("/Rotate", 0)), images=recs), f, indent=1)
    return len(recs)


def dump_vectors(tag, fn, pno):
    os.makedirs(os.path.join(WORK, "vector"), exist_ok=True)
    evs = list(W.walk(fn, pno))
    runs = W.text_runs(evs)
    texts = [dict(s=r["s"], x=R(r["x"]), y=R(r["y"]), m=[R(v) for v in r["m"]], font=r["font"], seq=r["seq"],
                  fill=r["fill"]) for r in runs]
    paths = []
    for e in evs:
        if e["kind"] != "path":
            continue
        paths.append(dict(seq=e["seq"], op=e["op"], fill=e["fill"], stroke=e["stroke"], lw=R(e["lw"]),
                          n_pts=e["n_pts"], curve=e["has_curve"], bbox=[R(v) for v in e["bbox"]],
                          sub=[[[R(x), R(y)] for x, y in sp] for sp in e["subpaths"]]))
    mb = [float(v) for v in W.reader(fn).pages[pno - 1].mediabox]
    json.dump(dict(tag=tag, file=fn, page=pno, mediabox=mb, texts=texts, paths=paths),
              open(os.path.join(WORK, "vector", tag + ".json"), "w", encoding="utf-8"))
    return len(texts), len(paths)


def glyph_box(d, code):
    """Bounding box of one glyph of an embedded TrueType font (same reading as 03_孔位定位核实/scripts/05_extract_tables.py)."""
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
            for c in (code, 0xF000 + code):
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


def dump_glyph_boxes():
    """Glyph boxes of the marker glyphs used on Drawing 3 (hole symbols) and Drawing 7 (source reference anchors)."""
    res = {}
    for tag, fn, pno, wanted in (("D03", "PRA_002.pdf", 1, (("/ESRIDefaultMarker", 33), ("/ESRIDefaultMarker", 34),
                                                             ("/ESRIEnviroHazardAnalysis", 65), ("/ESRIEnviroHazardAnalysis", 68))),
                                 ("D07", "PRA_003.pdf", 1, (("/ESRIShields", 79), ("/ESRIShields", 80)))):
        fonts = W.reader(fn).pages[pno - 1]["/Resources"]["/Font"]
        for name, code in wanted:
            key = f"{tag} {fn} p{pno} {name} char {code}"
            try:
                fd = fonts[name].get_object()["/FontDescriptor"].get_object()
                res[key] = glyph_box(fd["/FontFile2"].get_object().get_data(), code)
            except Exception as e:
                res[key] = dict(error=repr(e))
            print(key, res[key])
    json.dump(res, open(os.path.join(WORK, "marker_glyph_boxes.json"), "w"), indent=1)


if __name__ == "__main__":
    only = set(sys.argv[1:])
    for tag, fn, pno in PAGES:
        if only and tag not in only:
            continue
        ni = dump_images(tag, fn, pno)
        nt, npth = dump_vectors(tag, fn, pno)
        print(tag, fn, "p%d" % pno, ni, "images", nt, "text runs", npth, "paths")
    if not only or "glyphs" in only:
        dump_glyph_boxes()
