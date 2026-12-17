# Download BGS borehole scans for the 67 on-site records (OGL open data).
# Run: python -I 01_download_bgs_scans.py
# Existing files are kept (not re-downloaded); manifest covers all 67.
import csv, os, re, sys, time, urllib.request, urllib.error
from pypdf import PdfReader

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INDEX = os.path.join(BASE, "01_资料/公开数据", "bgs_onshoreboreholeindex_bbox500m.csv")
OUT = os.path.join(BASE, "01_资料/公开数据", "bgs_scan_samples")
MANIFEST = os.path.join(OUT, "bgs_scan_manifest.csv")
UA = "Mozilla/5.0 (research-script; python-urllib)"


def short_name(name):
    n = name.strip()
    rules = [
        (r"^CHANNEL TUNNEL RAIL LINK\s+", "CTRL_"),
        (r"^PIKE LANE SITE - DAGENHAM DOCK\s+", "PikeLane_"),
        (r"^POWER STATION\s+", "PowerStation_"),
        (r"^CHEQUERS LANE DAGENHAM DOCK$", "ChequersLane_DagenhamDock"),
        (r"^CHEQUERS LANE\s+", "ChequersLane_"),
        (r"^FORD MOTOR DAGENHAM FORDS\s+", "FordMotor_Fords"),
    ]
    for pat, rep in rules:
        if re.search(pat, n):
            n = re.sub(pat, rep, n)
            break
    return re.sub(r"[^A-Za-z0-9_]+", "_", n).strip("_")


def pdf_info(path):
    with open(path, "rb") as f:
        head = f.read(5)
    is_pdf = head == b"%PDF-"
    pages, enc = "", ""
    if is_pdf:
        try:
            r = PdfReader(path)
            enc = int(bool(r.is_encrypted))
            if r.is_encrypted:
                r.decrypt("")
            pages = len(r.pages)
        except Exception as e:  # noqa
            pages = "ERR:" + type(e).__name__
    return is_pdf, pages, enc


rows = []
with open(INDEX, encoding="utf-8-sig", newline="") as f:
    recs = [r for r in csv.DictReader(f) if r["in_site_bbox"] == "1"]
recs.sort(key=lambda r: (re.sub(r"\d+$", "", r["reference"]), int(re.search(r"(\d+)$", r["reference"]).group(1))))
print(len(recs), "on-site records")

for i, r in enumerate(recs, 1):
    bid = str(int(float(r["bgs_id"])))
    fn = f"BGS_{bid}_{r['reference']}_{short_name(r['name'])}.pdf"
    path = os.path.join(OUT, fn)
    status, note = "", ""
    if os.path.exists(path) and os.path.getsize(path) > 0:
        status, note = "", "already present, not re-downloaded"
    else:
        url = r["scan_url"]
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/pdf"})
                with urllib.request.urlopen(req, timeout=120) as resp:
                    status = resp.status
                    data = resp.read()
                with open(path, "wb") as g:
                    g.write(data)
                note = "downloaded"
                break
            except urllib.error.HTTPError as e:
                status, note = e.code, "HTTPError"
            except Exception as e:  # noqa
                status, note = "", "error:" + type(e).__name__
            time.sleep(3)
        time.sleep(1.0)
    if os.path.exists(path):
        is_pdf, pages, enc = pdf_info(path)
        size = os.path.getsize(path)
    else:
        is_pdf, pages, enc, size = False, "", "", 0
    rows.append({
        "reference": r["reference"], "name": r["name"], "easting": r["easting"], "northing": r["northing"],
        "precision": r["precision"], "length": r["length"], "bgs_id": bid, "scan_url": r["scan_url"],
        "file": fn, "bytes": size, "pages": pages, "is_pdf": int(is_pdf), "encrypted": enc,
        "http_status": status, "note": note,
    })
    print(i, fn, status, size, pages, note, flush=True)

with open(MANIFEST, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print("manifest:", MANIFEST)
print("pdf ok:", sum(r["is_pdf"] for r in rows), "of", len(rows))
