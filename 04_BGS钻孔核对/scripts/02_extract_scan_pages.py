# Extract the scanned page image (largest image XObject per page) from each PDF as PNG.
# No rendering library needed: 1-bit FlateDecode images are written directly as PNG;
# CCITT Group 4 images are wrapped in a TIFF header (then run 03_tif_to_png.py).
# Run: python -I 02_extract_scan_pages.py <pdf_dir_or_file> <out_dir> [first_page last_page]
import os, struct, sys, zlib
from pypdf import PdfReader


def write_png(path, w, h, bits, channels, raw):
    ctype = {1: 0, 3: 2}[channels]
    stride = (w * bits * channels + 7) // 8
    if len(raw) < stride * h:
        raise ValueError(f"short data {len(raw)} < {stride*h}")
    rows = bytearray()
    for y in range(h):
        rows.append(0)
        rows += raw[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, bits, ctype, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(bytes(rows), 6)))
        f.write(chunk(b"IEND", b""))


def extract(pdf, out_dir, p0=None, p1=None):
    r = PdfReader(pdf)
    if r.is_encrypted:
        r.decrypt("")
    stem = os.path.splitext(os.path.basename(pdf))[0]
    n = len(r.pages)
    res = []
    for i in range(n):
        if p0 is not None and not (p0 <= i + 1 <= p1):
            continue
        pg = r.pages[i]
        xo = pg["/Resources"].get("/XObject", {})
        best = None
        for k in xo:
            o = xo[k].get_object()
            if o.get("/Subtype") != "/Image":
                continue
            a = int(o["/Width"]) * int(o["/Height"])
            if best is None or a > best[0]:
                best = (a, k, o)
        if best is None:
            res.append((stem, i + 1, "no image"))
            continue
        _, k, o = best
        w, h, bits = int(o["/Width"]), int(o["/Height"]), int(o.get("/BitsPerComponent", 8))
        flt = o.get("/Filter")
        cs = o.get("/ColorSpace")
        base = os.path.join(out_dir, f"{stem}_p{i+1:02d}")
        flts = flt if isinstance(flt, list) else [flt]
        if "/DCTDecode" in flts:
            with open(base + ".jpg", "wb") as f:
                f.write(o._data)
            res.append((stem, i + 1, f"jpg {w}x{h}"))
        elif "/JPXDecode" in flts:
            with open(base + ".jp2", "wb") as f:
                f.write(o._data)
            res.append((stem, i + 1, f"jp2 {w}x{h}"))
        elif "/CCITTFaxDecode" in flts and len(flts) == 1:
            # Group 4 stream wrapped in a TIFF header; convert with 03_tif_to_png.py
            parms = o.get("/DecodeParms")
            k = int(parms.get("/K", 0)) if parms else 0
            b1 = bool(parms.get("/BlackIs1", False)) if parms else False
            if k >= 0:
                res.append((stem, i + 1, f"UNSUPPORTED CCITT K={k} {w}x{h}"))
                continue
            tags = [(256, 4, w), (257, 4, h), (258, 3, 1), (259, 3, 4), (262, 3, 1 if b1 else 0),
                    (273, 4, 8 + 2 + 8 * 12 + 4), (278, 4, h), (279, 4, len(o._data))]
            out = bytearray(b"II*" + bytes(1) + struct.pack("<I", 8) + struct.pack("<H", len(tags)))
            for t, typ, val in tags:
                out += struct.pack("<HHI", t, typ, 1) + (struct.pack("<HH", val, 0) if typ == 3 else struct.pack("<I", val))
            out += struct.pack("<I", 0)
            with open(base + ".tif", "wb") as f:
                f.write(bytes(out) + o._data)
            res.append((stem, i + 1, f"tif(G4) {w}x{h}"))
        elif "/CCITTFaxDecode" in flts or "/JBIG2Decode" in flts:
            res.append((stem, i + 1, f"UNSUPPORTED {flt} {w}x{h}"))
        else:
            raw = o.get_data()
            ch = 3 if cs == "/DeviceRGB" else 1
            if cs not in ("/DeviceGray", "/DeviceRGB"):
                res.append((stem, i + 1, f"UNSUPPORTED colourspace {cs} {w}x{h}"))
                continue
            write_png(base + ".png", w, h, bits, ch, raw)
            res.append((stem, i + 1, f"png {w}x{h} {bits}bit"))
    return n, res


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    p0 = int(sys.argv[3]) if len(sys.argv) > 3 else None
    p1 = int(sys.argv[4]) if len(sys.argv) > 4 else p0
    os.makedirs(out, exist_ok=True)
    files = [src] if src.lower().endswith(".pdf") else sorted(
        os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith(".pdf"))
    for f in files:
        try:
            n, res = extract(f, out, p0, p1)
            for s in res:
                print(s[0], "p", s[1], s[2])
        except Exception as e:  # noqa
            print("FAIL", os.path.basename(f), type(e).__name__, e)
