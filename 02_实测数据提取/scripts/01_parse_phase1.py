"""Phase 1 (Arup 2021) Appendix F1 soil screening table -> CSV.

Route 1 (primary): read the PDF page content streams directly. The table was
printed from Excel, so every table cell is one BT..ET text object with its own
Tm (x, y). Cells are assigned to a row by the y of the row label (x = 53.28)
and to a sample column by the x-centre of the BH_ID header cell on the same page.
Nothing is inferred: a cell that cannot be assigned is written to the log and
left out.

Inputs : config.P1_PDF, pages config.P1_PAGES
Outputs: data/phase1_soil_long.csv, data/phase1_samples.csv,
         data/phase1_determinands.csv, data/phase1_cells_raw.csv,
         checks/phase1_parse_log.txt
Usage  : python.exe -I 01_parse_phase1.py [pdf_path]
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from pypdf import PdfReader  # noqa: E402
from pypdf.generic import ContentStream  # noqa: E402

PDF = Path(sys.argv[1]) if len(sys.argv) > 1 else config.P1_PDF
P0, P1 = config.P1_PAGES

LABEL_X = 53.28            # x of row labels on every page
Y_BH, Y_STRATA, Y_DEPTH, Y_MOD, Y_DATE = 1128.12, 1116.0, 1101.12, 1088.64, 1078.92
Y_LEFT_HEADER = 1068.6     # "Analytical Parameter | Units | ..." header row (page 28 only)
ROW_TOL = 3.6              # row pitch is 10.44 pt; data cells sit 0.6-2.1 pt above the label baseline
COL_TOL = 20.0             # column pitch is 50.76 pt
LEFT_COLS = ["unit", "lod", "gac", "gac_source", "n_above_lod_printed",
             "n_above_gac_printed", "min_printed", "max_printed"]

log_lines = []


def log(msg):
    log_lines.append(msg)


def font_widths(page):
    out = {}
    for name, ref in page["/Resources"]["/Font"].items():
        f = ref.get_object()
        out[str(name)] = (int(f["/FirstChar"]), [float(w) for w in f["/Widths"]])
    return out


def text_width(parts, fw, fs, tc):
    first, widths = fw
    w = 0.0
    for p in parts:
        if isinstance(p, str):
            for ch in p:
                i = ord(ch) - first
                gw = widths[i] if 0 <= i < len(widths) else 500.0
                w += gw / 1000.0 * fs + tc
        else:
            w -= p / 1000.0 * fs
    return w


def page_cells(reader, pno):
    """Return every text object of the page as dict(x, y, cx, text, font, fs)."""
    page = reader.pages[pno - 1]
    fws = font_widths(page)
    cells = []
    font, fs, tc, cur = None, None, 0.0, None
    for operands, op in ContentStream(page.get_contents(), reader).operations:
        if op == b"BT":
            cur = {"x": None, "y": None, "parts": [], "font": font, "fs": fs, "tc": tc}
        elif op == b"Tf":
            font, fs = str(operands[0]), float(operands[1])
            if cur is not None:
                cur["font"], cur["fs"] = font, fs
        elif op == b"Tc":
            tc = float(operands[0])
            if cur is not None:
                cur["tc"] = tc
        elif op == b"Tm" and cur is not None:
            a = [float(v) for v in operands]
            if a[:4] != [1.0, 0.0, 0.0, 1.0]:
                log(f"p{pno}: non-identity text matrix {a}")
            if cur["x"] is None:
                cur["x"], cur["y"] = a[4], a[5]
            else:
                log(f"p{pno}: second Tm inside one text object at {a[4]},{a[5]}")
        elif op == b"TJ" and cur is not None:
            for it in operands[0]:
                if isinstance(it, (str, bytes)):
                    cur["parts"].append(it if isinstance(it, str) else it.decode("latin-1"))
                else:
                    cur["parts"].append(float(it))
        elif op in (b"Tj", b"'", b'"') and cur is not None:
            it = operands[-1]
            cur["parts"].append(it if isinstance(it, str) else it.decode("latin-1"))
        elif op == b"ET" and cur is not None:
            text = "".join(p for p in cur["parts"] if isinstance(p, str))
            w = text_width(cur["parts"], fws[cur["font"]], cur["fs"], cur["tc"])
            cells.append({"x": cur["x"], "y": cur["y"], "cx": cur["x"] + w / 2.0,
                          "text": text, "font": cur["font"], "fs": cur["fs"], "page": pno})
            cur = None
            tc = 0.0  # Tc is set inside q..Q in this file; reset per object
    return cells


def near(a, b, tol=0.6):
    return abs(a - b) <= tol


RE_LT = re.compile(r"^<\s*(-?[0-9]+(?:\.[0-9]+)?)$")
RE_NUM = re.compile(r"^-?[0-9]+(?:\.[0-9]+)?$")


def parse_value(raw):
    """-> (value_num or '', below_lod flag or '')"""
    s = raw.strip()
    m = RE_LT.match(s)
    if m:
        return m.group(1), 1
    if RE_NUM.match(s):
        return s, 0
    return "", ""


def main():
    reader = PdfReader(str(PDF))
    n_pages = P1 - P0 + 1
    assert n_pages % 3 == 0
    n_blocks = n_pages // 3

    samples = []            # one per sample column
    det_rows = {}           # (ptype, ridx) -> dict
    det_order = []
    values = []             # long rows
    raw_rows = []           # every cell with its assignment
    left_centres = None
    ref_labels = {}         # ptype -> list of label texts (from block 0)

    sample_base = 0
    for b in range(n_blocks):
        block_samples = None
        for ptype in range(3):
            pno = P0 + b * 3 + ptype
            cells = page_cells(reader, pno)

            # ---- header: sample columns --------------------------------------------
            bh = sorted([c for c in cells if near(c["y"], Y_BH, 0.1)], key=lambda c: c["x"])
            ncol = len(bh)
            sample_x0 = bh[0]["cx"] - 25.4          # left edge of first sample column
            centres = [c["cx"] for c in bh]
            pitch = [centres[i + 1] - centres[i] for i in range(ncol - 1)]
            if pitch and (max(pitch) - min(pitch) > 12 or min(pitch) < 40):
                log(f"p{pno}: irregular column pitch {min(pitch):.2f}..{max(pitch):.2f}")
            # use a regular grid fitted to first and last header centre (IDs differ in width)
            # -> grid centre i = c0 + i*50.76 is checked against the header centres
            def col_of(cx):
                best = min(range(ncol), key=lambda i: abs(centres[i] - cx))
                return best, abs(centres[best] - cx)

            def header_row(y):
                out = [""] * ncol
                for c in cells:
                    if near(c["y"], y, 0.1) and c["cx"] > sample_x0:
                        i, d = col_of(c["cx"])
                        if d > COL_TOL:
                            log(f"p{pno}: header cell '{c['text']}' at x={c['x']} y={c['y']} not assigned (d={d:.1f})")
                            continue
                        if out[i]:
                            log(f"p{pno}: header collision col {i} y={y}: '{out[i]}' / '{c['text']}'")
                        out[i] = c["text"].strip()
                return out

            ids = [c["text"].strip() for c in bh]
            strata = header_row(Y_STRATA)
            depth = header_row(Y_DEPTH)
            if ptype == 0:
                mod = header_row(Y_MOD)
                date = header_row(Y_DATE)
                block_samples = []
                for i in range(ncol):
                    block_samples.append({
                        "sample_col_index": sample_base + i + 1, "block": b + 1, "col_in_block": i + 1,
                        "hole_id": ids[i], "strata": strata[i], "depth_m": depth[i],
                        "depth_mOD": mod[i], "date_sampled": date[i], "first_page": pno})
                    for k in ("strata", "depth_m", "depth_mOD", "date_sampled"):
                        if not block_samples[-1][k]:
                            log(f"p{pno}: sample col {sample_base + i + 1} ({ids[i]}): header field {k} is empty in the PDF")
                samples.extend(block_samples)
            else:
                # continuation pages repeat BH_ID / Strata / Depth: must agree with page A
                for i in range(ncol):
                    s = block_samples[i]
                    if (ids[i], strata[i], depth[i]) != (s["hole_id"], s["strata"], s["depth_m"]):
                        log(f"p{pno}: header mismatch with first page of block at col {i + 1}: "
                            f"{(ids[i], strata[i], depth[i])} vs {(s['hole_id'], s['strata'], s['depth_m'])}")
                if ncol != len(block_samples):
                    log(f"p{pno}: column count {ncol} differs from first page of block {len(block_samples)}")

            # ---- row labels --------------------------------------------------------
            header_ys = (Y_BH, Y_STRATA, Y_DEPTH) + ((Y_MOD, Y_DATE) if ptype == 0 else ())
            top_data_y = (Y_LEFT_HEADER - 3) if ptype == 0 else (Y_DEPTH - 5)
            labels = sorted([c for c in cells if near(c["x"], LABEL_X, 0.01) and 40 < c["y"] < top_data_y
                             and c["text"].strip() != "Screened against commercial criteria"],
                            key=lambda c: -c["y"])
            # label continuation fragments (e.g. '- EC44') sit right of the label, left of the data
            label_right_limit = 229.0
            for lab in labels:
                frags = [c for c in cells if c is not lab and c["x"] < label_right_limit
                         and c["x"] > LABEL_X + 1 and abs(c["y"] - lab["y"]) <= ROW_TOL and c["text"].strip()]
                txt = lab["text"]
                for fr in sorted(frags, key=lambda c: c["x"]):
                    txt = txt.rstrip() + " " + fr["text"].strip()
                lab["label"] = re.sub(r"\s+", " ", txt).strip()
                lab["bold"] = lab["font"] == "/F2"
            lab_texts = [lab["label"] for lab in labels]
            if b == 0:
                ref_labels[ptype] = lab_texts
            elif lab_texts != ref_labels[ptype]:
                log(f"p{pno}: row label list differs from page {P0 + ptype}")
                raise SystemExit(f"label list mismatch on page {pno}")
            lab_ys = [lab["y"] for lab in labels]

            def row_of(y):
                best = min(range(len(labels)), key=lambda i: abs(lab_ys[i] + 1.3 - y))
                return best, abs(lab_ys[best] + 1.3 - y)

            # ---- left columns (block 1 only) --------------------------------------
            if b == 0:
                if ptype == 0:
                    hdr = sorted([c for c in cells if near(c["y"], Y_LEFT_HEADER, 0.1) and c["x"] > 229],
                                 key=lambda c: c["x"])
                    # header cells: Units, 'Limit of', GAC, 'GAC ', >LOD, >Criteria, Min., Max.
                    assert len(hdr) == 8, [c["text"] for c in hdr]
                    left_centres = [c["cx"] for c in hdr]
                    log("left column header centres: " + ", ".join(f"{h['text'].strip()}={h['cx']:.1f}" for h in hdr))
                group, subgroup = ("", "") if ptype == 0 else group_carry
                for ridx, lab in enumerate(labels):
                    left = {k: "" for k in LEFT_COLS}
                    for c in cells:
                        if 229 < c["cx"] < sample_x0 - 60 and c["y"] < top_data_y:
                            r, dy = row_of(c["y"])
                            if r == ridx and dy <= ROW_TOL:
                                j = min(range(8), key=lambda i: abs(left_centres[i] - c["cx"]))
                                key = LEFT_COLS[j]
                                if left[key]:
                                    log(f"p{pno}: left-column collision row '{lab['label']}' {key}: '{left[key]}' / '{c['text']}'")
                                left[key] = c["text"].strip()
                    has_unit = left["unit"] not in ("", "-")
                    has_cells = any(c["cx"] > sample_x0 and c["y"] < top_data_y
                                    and abs(lab["y"] + 1.3 - c["y"]) <= ROW_TOL for c in cells)
                    # determinand = has a unit; text_row = no unit but has sample cells (e.g. TIC);
                    # heading = label only. Bold heading starts a group, non-bold unit-less row a subgroup.
                    row_type = "determinand" if has_unit else ("text_row" if has_cells else "heading")
                    if not has_unit:
                        if lab["bold"]:
                            group, subgroup = lab["label"], ""
                        else:
                            subgroup = lab["label"]
                    det_rows[(ptype, ridx)] = {
                        "det_id": f"{'ABC'[ptype]}{ridx + 1:03d}", "table_page_type": "ABC"[ptype],
                        "row_in_page": ridx + 1, "row_type": row_type,
                        "group": ("" if row_type == "heading" else group),
                        "subgroup": (subgroup if has_unit else ""),
                        "determinand": lab["label"], **left,
                        "label_bold": int(lab["bold"]), "source_page_block1": pno}
                    det_order.append((ptype, ridx))
                group_carry = (group, subgroup)

            # ---- sample cells ------------------------------------------------------
            seen = {}
            for c in cells:
                if c["y"] >= top_data_y or c["y"] < 40 or c["cx"] <= sample_x0:
                    continue
                if any(near(c["y"], hy, 0.1) for hy in header_ys):
                    continue
                r, dy = row_of(c["y"])
                i, dx = col_of(c["cx"])
                ok = dy <= ROW_TOL and dx <= COL_TOL
                raw_rows.append([pno, f"{c['x']:.2f}", f"{c['y']:.2f}", f"{c['cx']:.2f}", c["text"],
                                 det_rows[(ptype, r)]["det_id"] if ok else "", (sample_base + i + 1) if ok else "",
                                 f"{dx:.2f}", f"{dy:.2f}"])
                if not ok:
                    log(f"p{pno}: cell '{c['text']}' at x={c['x']:.2f} y={c['y']:.2f} NOT assigned (dx={dx:.1f}, dy={dy:.1f})")
                    continue
                key = (r, i)
                if key in seen:
                    log(f"p{pno}: two cells in row '{labels[r]['label']}' col {i + 1}: '{seen[key]}' / '{c['text']}' (second ignored)")
                    continue
                seen[key] = c["text"]
                d = det_rows[(ptype, r)]
                raw = c["text"].strip()
                if d["row_type"] == "heading":
                    if raw not in ("-", ""):
                        log(f"p{pno}: heading row '{d['determinand']}' has a value '{raw}' in col {i + 1}")
                    continue
                if raw in ("-", ""):
                    continue
                num, lt = parse_value(raw)
                s = block_samples[i]
                values.append([s["sample_col_index"], s["hole_id"], s["strata"], s["depth_m"], s["depth_mOD"],
                               s["date_sampled"], d["det_id"], d["group"], d["determinand"], d["unit"],
                               raw, num, lt, pno])
            # empty cells: count for the log only
            n_expected = sum(1 for (pt, _r), d in det_rows.items() if pt == ptype and d["row_type"] != "heading") * ncol
            n_seen = sum(1 for (r, i) in seen if det_rows[(ptype, r)]["row_type"] != "heading")
            if n_seen != n_expected:
                log(f"p{pno}: {n_expected - n_seen} determinand cells have no text object (blank in the PDF)")
        sample_base += len(block_samples)

    # ---- write ---------------------------------------------------------------------
    with open(config.DATA / "phase1_samples.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        cols = ["sample_col_index", "block", "col_in_block", "hole_id", "strata", "depth_m", "depth_mOD",
                "date_sampled", "first_page"]
        w.writerow(cols)
        for s in samples:
            w.writerow([s[c] for c in cols])
    with open(config.DATA / "phase1_determinands.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        cols = ["det_id", "table_page_type", "row_in_page", "row_type", "group", "subgroup", "determinand"] + LEFT_COLS + \
               ["label_bold", "source_page_block1"]
        w.writerow(cols)
        for k in det_order:
            w.writerow([det_rows[k][c] for c in cols])
    with open(config.DATA / "phase1_soil_long.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sample_col_index", "hole_id", "strata", "depth_m", "depth_mOD", "date_sampled", "det_id",
                    "group", "determinand", "unit", "value_raw", "value_num", "below_lod", "source_page"])
        w.writerows(values)
    with open(config.DATA / "phase1_cells_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["page", "x", "y", "x_centre", "text", "det_id", "sample_col_index", "dx_to_col", "dy_to_row"])
        w.writerows(raw_rows)

    n_det = sum(1 for d in det_rows.values() if d["row_type"] == "determinand")
    n_txt = sum(1 for d in det_rows.values() if d["row_type"] == "text_row")
    holes = sorted({s["hole_id"] for s in samples})
    summary = [f"source: {PDF.name} pages {P0}-{P1}",
               f"blocks: {n_blocks}; sample columns: {len(samples)}; distinct hole IDs: {len(holes)}",
               f"strata counts: {dict(Counter(s['strata'] for s in samples))}",
               f"table rows: {len(det_rows)}: determinand rows (have a unit) {n_det}, unit-less rows with sample cells {n_txt}, "
               f"headings {len(det_rows) - n_det - n_txt}",
               f"long-format rows written (cells with a result, '-' and blanks excluded): {len(values)}",
               f"non-numeric results kept as text: {sum(1 for v in values if v[11] == '')}",
               f"log messages: {len(log_lines)}"]
    with open(config.CHECKS / "phase1_parse_log.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(summary) + "\n\n" + "\n".join(log_lines) + "\n")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
