"""Export text runs, painted paths and marker glyph positions (page points) of each drawing page to JSON,
straight from the content streams.  Output: work/vector/<tag>.json
Run with the pypdf interpreter:  python -I -X utf8 scripts/04_export_vectors.py [tag ...]
"""
import os, sys, json, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdfwalk as W
spec = importlib.util.spec_from_file_location("ex", os.path.join(W.HERE, "02_extract_images.py"))
ex = importlib.util.module_from_spec(spec); spec.loader.exec_module(ex)

OUT = os.path.join(W.ROOT, "work", "vector")
os.makedirs(OUT, exist_ok=True)
R = lambda v: round(float(v), 3)

def main(only=None):
    for tag, fn, pno in ex.PAGES:
        if only and tag not in only:
            continue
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
                  open(os.path.join(OUT, tag + ".json"), "w", encoding="utf-8"))
        print(tag, len(texts), "text runs", len(paths), "paths")

if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
