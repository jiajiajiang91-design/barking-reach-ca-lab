"""Second, independent parse route for the Phase 1 table, compared with route 1.

Route 1 (01_parse_phase1.py) places cells by their x/y coordinates in the content stream.
Route 2 (this script) ignores coordinates: it uses the plain text lines returned by
pypdf's extract_text() and re-attaches row labels by ORDER:
  - pp28-30: each line is "<label> <unit> <LOD> ... <min> <max> <v1> ... <v18>";
             the last 18 tokens are the sample values.
  - pp31-63: the row labels are listed first, then one line per row in the same order;
             rows that are headings (label-only lines on pp28-30) have no value line.
A row is compared only if its line splits into exactly one token per sample column
('<' is joined to the number after it). Rows with free-text cells (asbestos type names,
TIC) or blank cells cannot be tokenised this way and are reported as
'not comparable by route 2'.

Output: checks/phase1_second_route.csv (per determinand), checks/phase1_second_route_summary.txt
Usage : python.exe -I 03_phase1_second_route.py
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from pypdf import PdfReader  # noqa: E402

P0, P1 = config.P1_PAGES
RE_ID = re.compile(r"^[A-Z]{2,3}\d+[A-Z]?(\(\d+\))?$")
RE_FOOT = re.compile(r"^\d\d/\d\d/\d{4} \[")
ASB_OK = {"Detected", "Not-detected", "-"}   # unit-less/text rows are compared only if every token is one of these
FOCUS = ["Asbestos in Soil", "Arsenic (aqua regia extractable)", "Lead (aqua regia extractable)", "Total Cyanide",
         "Benzo(a)pyrene", "Benzene"]


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def tokens(line):
    out, toks, i = [], line.split(), 0
    while i < len(toks):
        if toks[i] == "<" and i + 1 < len(toks):
            out.append("< " + toks[i + 1])
            i += 2
        else:
            out.append(toks[i])
            i += 1
    return out


def main():
    reader = PdfReader(str(config.P1_PDF))
    dets = list(csv.DictReader(open(config.DATA / "phase1_determinands.csv", encoding="utf-8")))
    by_type = defaultdict(list)
    for d in dets:
        by_type[d["table_page_type"]].append(d)
    r1 = defaultdict(dict)                      # det_id -> {sample_col_index: value_raw}
    for r in csv.DictReader(open(config.DATA / "phase1_soil_long.csv", encoding="utf-8")):
        r1[r["det_id"]][int(r["sample_col_index"])] = norm(r["value_raw"])
    samples = list(csv.DictReader(open(config.DATA / "phase1_samples.csv", encoding="utf-8")))

    notes = []
    r2 = defaultdict(dict)                      # det_id -> {sample_col_index: token}
    not_comparable = defaultdict(list)          # det_id -> pages
    is_data = {}                                # ptype -> list of bool per label (route 2's own reading)
    labels_ref = {}
    base = 0
    n_blocks = (P1 - P0 + 1) // 3
    # labels as listed on the first continuation block (pages P0+3 .. P0+5), route 2's own source
    for ptype in range(3):
        lines = [norm(x) for x in (reader.pages[P0 + 3 + ptype - 1].extract_text() or "").splitlines()]
        start = lines.index("Analytical Parameter") + 1 if ptype == 0 else lines.index("Screened against commercial criteria") + 1
        labs = []
        for ln in lines[start:]:
            t = ln.split()
            if t and all(RE_ID.match(x) for x in t):
                break
            if ln == "Screened against commercial criteria":
                continue
            labs.append(ln)
        labels_ref[ptype] = labs
        want = [norm(d["determinand"]) for d in by_type["ABC"[ptype]]]
        if labs != want:
            notes.append(f"label order differs between routes on page type {'ABC'[ptype]}: "
                         f"{[(a, b) for a, b in zip(labs, want) if a != b][:5]} (len {len(labs)} vs {len(want)})")

    for b in range(n_blocks):
        ncol = None
        for ptype in range(3):
            pno = P0 + b * 3 + ptype
            lines = [norm(x) for x in (reader.pages[pno - 1].extract_text() or "").splitlines()]
            labs = labels_ref[ptype]
            dlist = by_type["ABC"[ptype]]
            if b == 0:
                # header line carries BH_ID tokens after the text 'BH_ID'
                hdr = next(ln for ln in lines if " BH_ID " in ln)
                ids = hdr.split(" BH_ID ")[1].split()
                ncol = len(ids)
                k = 0
                flags = [False] * len(labs)
                for ln in lines:
                    if k >= len(labs):
                        break
                    lab = labs[k]
                    if ln == lab or ln.startswith(lab + " "):
                        rest = ln[len(lab):].strip()
                        # a data row carries at least one token per sample column after the label
                        # (heading rows such as 'General Inorganics' carry only a few left-column tokens)
                        tk = tokens(rest) if rest else []
                        flags[k] = len(tk) >= ncol
                        if flags[k]:
                            vals = tk[-ncol:]
                            for i, v in enumerate(vals):
                                if v != "-":
                                    r2[dlist[k]["det_id"]][base + i + 1] = v
                            # free-text rows (asbestos names) cannot be split reliably
                            if dlist[k]["unit"] in ("Type", "") and not set(vals) <= ASB_OK:
                                not_comparable[dlist[k]["det_id"]].append(pno)
                                r2[dlist[k]["det_id"]] = {kk: vv for kk, vv in r2[dlist[k]["det_id"]].items()
                                                          if not (base < kk <= base + ncol)}
                        k += 1
                if k != len(labs):
                    notes.append(f"p{pno}: only {k} of {len(labs)} labels located in order")
                is_data[ptype] = flags
            else:
                idx = next(i for i, ln in enumerate(lines) if ln.split() and all(RE_ID.match(x) for x in ln.split()))
                ids = lines[idx].split()
                ncol = len(ids)
                nhead = 5 if ptype == 0 else 3
                vlines = []
                for ln in lines[idx + nhead:]:
                    if RE_FOOT.match(ln):
                        break
                    vlines.append(ln)
                data_idx = [i for i, f in enumerate(is_data[ptype]) if f]
                if len(vlines) != len(data_idx):
                    notes.append(f"p{pno}: {len(vlines)} value lines but {len(data_idx)} data rows expected - page skipped")
                    for i in data_idx:
                        not_comparable[dlist[i]["det_id"]].append(pno)
                    continue
                for ln, i in zip(vlines, data_idx):
                    tk = tokens(ln)
                    did = dlist[i]["det_id"]
                    if len(tk) != ncol or (dlist[i]["unit"] in ("Type", "") and not set(tk) <= ASB_OK):
                        not_comparable[did].append(pno)
                        continue
                    for c, v in enumerate(tk):
                        if v != "-":
                            r2[did][base + c + 1] = v
            # header agreement between routes
            want_ids = [s["hole_id"] for s in samples[base:base + ncol]]
            if ids != want_ids:
                notes.append(f"p{pno}: BH_ID line differs between routes")
        base += ncol

    # route-2 view of which rows are data rows vs route 1
    for ptype in range(3):
        for d, f in zip(by_type["ABC"[ptype]], is_data[ptype]):
            if f != (d["row_type"] != "heading"):
                notes.append(f"row type differs: {d['det_id']} {d['determinand']} route1={d['row_type']} route2_data={f}")

    out, tot_cmp, tot_dis = [], 0, 0
    disagreements = []
    for d in dets:
        if d["row_type"] == "heading":
            continue
        did = d["det_id"]
        skip_cols = set()
        for pno in not_comparable.get(did, []):
            b = (pno - P0) // 3
            for s in samples:
                if int(s["block"]) == b + 1:
                    skip_cols.add(int(s["sample_col_index"]))
        a = {k: v for k, v in r1[did].items() if k not in skip_cols}
        c = {k: v for k, v in r2[did].items() if k not in skip_cols}
        keys = set(a) | set(c)
        dis = [(k, a.get(k, "-"), c.get(k, "-")) for k in sorted(keys) if a.get(k) != c.get(k)]
        tot_cmp += len(keys)
        tot_dis += len(dis)
        for k, x, y in dis:
            disagreements.append(f"{did} {d['determinand']} sample_col {k}: route1='{x}' route2='{y}'")
        out.append([did, d["group"], d["determinand"], len(r1[did]), len(keys), len(keys) - len(dis), len(dis),
                    len(skip_cols), ",".join(str(p) for p in sorted(set(not_comparable.get(did, []))))])
    with open(config.CHECKS / "phase1_second_route.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["det_id", "group", "determinand", "n_results_route1", "n_results_compared", "n_agree",
                    "n_disagree", "n_sample_columns_not_comparable", "pages_not_comparable_by_route2"])
        w.writerows(out)

    full = sum(1 for r in out if r[6] == 0 and r[7] == 0)
    lines = [f"determinand rows: {len(out)}",
             f"rows fully compared over all 304 sample columns with zero disagreement: {full}",
             f"result cells compared: {tot_cmp}; disagreements: {tot_dis}",
             f"rows with at least one block not comparable by route 2: {sum(1 for r in out if r[7] > 0)}",
             "", "focus determinands (route 1 results / compared / agree / disagree / columns not comparable):"]
    for r in out:
        if r[2] in FOCUS or r[2].startswith("TPH-CWG") or r[2].startswith("Total TPH"):
            lines.append(f"  {r[0]} [{r[1]}] {r[2]}: {r[3]} / {r[4]} / {r[5]} / {r[6]} / {r[7]}")
    lines += ["", "rows not fully comparable by route 2:"]
    for r in out:
        if r[7] > 0:
            lines.append(f"  {r[0]} {r[2]}: {r[7]} sample columns (pages {r[8]})")
    lines += ["", "notes:"] + [f"  {n}" for n in notes] + ["", "disagreements:"] + [f"  {x}" for x in disagreements]
    with open(config.CHECKS / "phase1_second_route_summary.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(lines[:60]))
    print("... notes:", len(notes), "disagreements:", len(disagreements))
    for n in notes[:20]:
        print("  ", n)
    for n in disagreements[:20]:
        print("  ", n)


if __name__ == "__main__":
    main()
