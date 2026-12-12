# Extract the main page image from scanned pages of the Arup PRA PDFs.
# CCITT G4 streams are wrapped in a TIFF header (no decoding here); JPEG streams are written as-is.
# Run: python -I 05_extract_pra_page_images.py <pdf> <out_dir> <page> [<page> ...]   (1-based, "a-b" ranges allowed)
# Then convert/crop with 04_view_crop.py (PIL reads the .tif/.jpg).
import os, struct, sys, zlib
from pypdf import PdfReader


def tiff_g4(w, h, data, black_is_1):
    # minimal single-strip TIFF, Compression=4 (Group 4)
    tags = [
        (256, 4, 1, w), (257, 4, 1, h), (258, 3, 1, 1), (259, 3, 1, 4),
        (262, 3, 1, 1 if black_is_1 else 0), (273, 4, 1, 0), (278, 4, 1, h), (279, 4, 1, len(data)),
    ]
    hdr_len = 8 + 2 + len(tags) * 12 + 4
    out = bytearray(b"II*\x00" + struct.pack("<I", 8) + struct.pack("<H", len(tags)))
    for t, typ, cnt, val in tags:
        if t == 273:
            val = hdr_len
        out += struct.pack("<HHI", t, typ, cnt) + (struct.pack("<HH", val, 0) if typ == 3 else struct.pack("<I", val))
    out += struct.pack("<I", 0)
    return bytes(out) + data


def main():
    pdf, out = sys.argv[1], sys.argv[2]
    pages = []
    for a in sys.argv[3:]:
        if "-" in a:
            s, e = a.split("-")
            pages += list(range(int(s), int(e) + 1))
        else:
            pages.append(int(a))
    os.makedirs(out, exist_ok=True)
    r = PdfReader(pdf)
    if r.is_encrypted:
        r.decrypt("")
    stem = os.path.splitext(os.path.basename(pdf))[0]
    for p in pages:
        pg = r.pages[p - 1]
        xo = pg["/Resources"].get("/XObject", {})
        best = None
        for k in xo:
            o = xo[k].get_object()
            if o.get("/Subtype") == "/Image":
                a = int(o["/Width"]) * int(o["/Height"])
                if best is None or a > best[0]:
                    best = (a, o)
        if not best:
            print(stem, p, "no image (vector/text page)")
            continue
        o = best[1]
        w, h = int(o["/Width"]), int(o["/Height"])
        flt = o.get("/Filter")
        flts = [str(f) for f in (flt if isinstance(flt, list) else [flt])]
        parms = o.get("/DecodeParms")
        if isinstance(parms, list):
            parms = [x.get_object() if x is not None else None for x in parms]
            parms = parms[-1]
        base = os.path.join(out, f"{stem}_p{p:03d}")
        raw = o._data
        if flts[0] == "/FlateDecode" and len(flts) > 1:
            raw = zlib.decompress(raw)
            flts = flts[1:]
        if flts[0] == "/CCITTFaxDecode":
            k = int(parms.get("/K", 0)) if parms else 0
            b1 = bool(parms.get("/BlackIs1", False)) if parms else False
            if k >= 0:
                print(stem, p, "CCITT K>=0 not handled", k)
                continue
            with open(base + ".tif", "wb") as f:
                f.write(tiff_g4(w, h, raw, b1))
            print(stem, p, f"tif {w}x{h} rot={pg.get('/Rotate')}")
        elif flts[0] == "/DCTDecode":
            with open(base + ".jpg", "wb") as f:
                f.write(raw)
            print(stem, p, f"jpg {w}x{h} rot={pg.get('/Rotate')}")
        elif flts[0] == "/FlateDecode":
            data = o.get_data()
            cs = o.get("/ColorSpace")
            ch = 3 if cs == "/DeviceRGB" else 1
            bits = int(o.get("/BitsPerComponent", 8))
            maxv = (1 << bits) - 1
            with open(base + (".ppm" if ch == 3 else ".pgm"), "wb") as f:
                if bits == 8:
                    f.write(b"P6\n" if ch == 3 else b"P5\n")
                    f.write(f"{w} {h}\n{maxv}\n".encode())
                    f.write(data)
                else:
                    print(stem, p, "unhandled bits", bits)
                    continue
            print(stem, p, f"pnm {w}x{h} rot={pg.get('/Rotate')}")
        else:
            print(stem, p, "unhandled filter", flts)


main()
