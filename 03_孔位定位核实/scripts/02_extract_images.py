"""Dump the embedded image XObjects of the drawing pages (raw JPEG bytes, or raw decoded samples for Flate images)
together with their placement matrices. No resampling. Output: work/images/<tag>/ + placements.json
Run with the pypdf interpreter:  python -I scripts/02_extract_images.py
"""
import os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdfwalk as W

OUT = os.path.join(W.ROOT, "work", "images")
S = "GCRA_InitialRemediationStrategy_Seg%03d.pdf"
PAGES = (
    [("D%02d" % (4 + i), S % 1, 94 + i) for i in range(6)]                      # Drawings 4-9
    + [("GW_S2p%02d" % p, S % 2, p) for p in range(1, 18)]
    + [("GW_S3p%02d" % p, S % 3, p) for p in range(1, 17)]
    + [("GW_S4p%02d" % p, S % 4, p) for p in range(1, 8)]
    + [("ZONES", S % 4, 8)]
    + [("CONT_S4p66", S % 4, 66), ("CONT_S4p67", S % 4, 67)]
    + [("CONT_S5p%02d" % p, S % 5, p) for p in range(1, 8)]
    + [("P2_p41", "Phase2_GCRA_p0001-0100.pdf", 41), ("P2_p74", "Phase2_GCRA_p0001-0100.pdf", 74),
       ("P2_p76", "Phase2_GCRA_p0001-0100.pdf", 76), ("AGI_p6", "255788_AdditionalGI_Buildings.pdf", 6)]
)

def main(only=None):
    for tag, fn, pno in PAGES:
        if only and tag not in only:
            continue
        d = os.path.join(OUT, tag)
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
                       bpc=int(o.get("/BitsPerComponent", 8)), seq=ev["seq"])
            if flt == ["/DCTDecode"]:
                data = o._data  # raw JPEG bytes, undecoded
                rec["file"] = rec["name"] + ".jpg"
                rec["colorspace"] = str(cs)
            else:
                data = o.get_data()  # Flate-decoded samples
                rec["file"] = rec["name"] + ".raw"
                if isinstance(cs, list) or hasattr(cs, "__getitem__") and not isinstance(cs, str):
                    cs = [c.get_object() if hasattr(c, "get_object") else c for c in cs]
                    if str(cs[0]) == "/Indexed":
                        lut = cs[3]
                        lut = lut.get_data() if hasattr(lut, "get_data") else (lut if isinstance(lut, bytes) else str(lut).encode("latin-1"))
                        with open(os.path.join(d, rec["name"] + ".lut"), "wb") as f:
                            f.write(lut)
                        rec["colorspace"] = "Indexed/" + str(cs[1])
                    else:
                        rec["colorspace"] = str(cs[0])
                else:
                    rec["colorspace"] = str(cs)
            with open(os.path.join(d, rec["file"]), "wb") as f:
                f.write(data)
            recs.append(rec)
        mb = [float(v) for v in page.mediabox]
        with open(os.path.join(d, "placements.json"), "w", encoding="utf-8") as f:
            json.dump(dict(tag=tag, file=fn, page=pno, mediabox=mb, images=recs), f, indent=1)
        print(tag, fn, pno, len(recs), "images")

if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
