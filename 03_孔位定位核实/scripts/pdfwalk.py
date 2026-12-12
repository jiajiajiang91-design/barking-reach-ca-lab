"""Minimal PDF content-stream walker built on pypdf.
Returns text shows, painted paths and XObject placements with page coordinates (points, origin bottom-left).
No rendering, no guessing: everything comes from operands in the stream.
"""
import os
from pypdf import PdfReader
from pypdf.generic import ContentStream

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(os.path.dirname(ROOT), "01_资料/规划申请/21-00903-AOD_规划条件9a附件")
PUB = os.path.join(os.path.dirname(ROOT), "01_资料/公开数据")

_readers = {}
def reader(fn):
    if fn not in _readers:
        _readers[fn] = PdfReader(os.path.join(SRC, fn))
    return _readers[fn]

def mat_mul(m, n):
    # both as (a,b,c,d,e,f); result = m applied first, then n  (row-vector convention of PDF)
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a*A + b*C, a*B + b*D, c*A + d*C, c*B + d*D, e*A + f*C + E, e*B + f*D + F)

def apply(m, x, y):
    a, b, c, d, e, f = m
    return (a*x + c*y + e, b*x + d*y + f)

def _s(op):
    return op.decode("latin-1") if isinstance(op, bytes) else op

def _txt(o):
    if isinstance(o, bytes):
        return o.decode("latin-1")
    return str(o)

def walk(fn, pno, content=None, base_ctm=(1, 0, 0, 1, 0, 0), resources=None, depth=0, into_forms=True):
    """Yield dict events: kind in {'text','path','xobj'}."""
    rd = reader(fn)
    page = rd.pages[pno - 1]
    if content is None:
        content = page.get_contents()
        resources = page.get("/Resources")
    cs = ContentStream(content, rd)
    ctm = base_ctm
    st = dict(fill=None, stroke=None, lw=1.0, font=None, fs=0.0)
    stack = []
    tm = tlm = (1, 0, 0, 1, 0, 0)
    leading = 0.0
    cur = []       # current path: list of subpaths, each list of (x,y)
    seq = 0
    for operands, op in cs.operations:
        op = _s(op)
        seq += 1
        if op == "q":
            stack.append((ctm, dict(st)))
        elif op == "Q":
            if stack:
                ctm, st = stack.pop()
        elif op == "cm":
            ctm = mat_mul(tuple(float(v) for v in operands), ctm)
        elif op in ("rg", "g", "k", "sc", "scn"):
            st["fill"] = tuple(round(float(v), 4) for v in operands if isinstance(v, (int, float)) or hasattr(v, "as_numeric"))
        elif op in ("RG", "G", "K", "SC", "SCN"):
            st["stroke"] = tuple(round(float(v), 4) for v in operands if isinstance(v, (int, float)) or hasattr(v, "as_numeric"))
        elif op == "w":
            st["lw"] = float(operands[0])
        elif op == "m":
            cur.append([apply(ctm, float(operands[0]), float(operands[1]))])
        elif op == "l":
            if cur:
                cur[-1].append(apply(ctm, float(operands[0]), float(operands[1])))
        elif op in ("c", "v", "y"):
            if cur:
                v = [float(x) for x in operands]
                for i in range(0, len(v), 2):
                    cur[-1].append(apply(ctm, v[i], v[i + 1]))
                cur[-1].append(("curve",))
        elif op == "re":
            x, y, w, h = (float(v) for v in operands)
            cur.append([apply(ctm, x, y), apply(ctm, x + w, y), apply(ctm, x + w, y + h), apply(ctm, x, y + h), ("close",)])
        elif op == "h":
            if cur:
                cur[-1].append(("close",))
        elif op in ("S", "s", "f", "F", "f*", "B", "B*", "b", "b*", "n"):
            if cur and op != "n":
                pts = [p for sp in cur for p in sp if len(p) == 2]
                if pts:
                    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
                    yield dict(kind="path", seq=seq, op=op, fill=st["fill"], stroke=st["stroke"], lw=st["lw"],
                               n_sub=len(cur), n_pts=len(pts), has_curve=any(("curve",) in sp for sp in cur),
                               bbox=(min(xs), min(ys), max(xs), max(ys)), subpaths=[[p for p in sp if len(p) == 2] for sp in cur])
            cur = []
        elif op == "BT":
            tm = tlm = (1, 0, 0, 1, 0, 0)
        elif op == "Tf":
            st["font"] = str(operands[0]); st["fs"] = float(operands[1])
        elif op == "TL":
            leading = float(operands[0])
        elif op == "Tm":
            tm = tlm = tuple(float(v) for v in operands)
        elif op in ("Td", "TD"):
            tx, ty = float(operands[0]), float(operands[1])
            if op == "TD":
                leading = -ty
            tlm = mat_mul((1, 0, 0, 1, tx, ty), tlm); tm = tlm
        elif op == "T*":
            tlm = mat_mul((1, 0, 0, 1, 0, -leading), tlm); tm = tlm
        elif op in ("Tj", "TJ", "'", '"'):
            if op in ("'", '"'):
                tlm = mat_mul((1, 0, 0, 1, 0, -leading), tlm); tm = tlm
            o = operands[-1]
            if op == "TJ":
                s = "".join(_txt(x) for x in o if not isinstance(x, (int, float)) and not hasattr(x, "as_numeric"))
            else:
                s = _txt(o)
            full = mat_mul(tm, ctm)
            yield dict(kind="text", seq=seq, font=st["font"], fs=st["fs"], s=s, x=full[4], y=full[5], m=full[:4],
                       fill=st["fill"], stroke=st["stroke"])
        elif op == "Do":
            name = str(operands[0])
            xo = resources["/XObject"][name].get_object() if resources and "/XObject" in resources else None
            sub = xo.get("/Subtype") if xo is not None else None
            yield dict(kind="xobj", seq=seq, name=name, subtype=str(sub), ctm=ctm,
                       w=int(xo.get("/Width", 0)) if xo is not None else 0, h=int(xo.get("/Height", 0)) if xo is not None else 0)
            if into_forms and sub == "/Form" and depth < 4:
                fm = xo.get("/Matrix")
                c2 = mat_mul(tuple(float(v) for v in fm), ctm) if fm else ctm
                for ev in walk(fn, pno, content=xo, base_ctm=c2, resources=xo.get("/Resources", resources), depth=depth + 1):
                    ev["in_form"] = name
                    yield ev

def text_runs(events, gap_factor=1.6):
    """Join consecutive single text shows that lie on the same baseline with the same font/matrix into runs.
    A run breaks when font or matrix changes, the baseline moves, or the advance exceeds gap_factor * font height.
    Returns dicts with s, x, y (origin of first glyph), x_last, y_last (origin of last show), m, font."""
    runs = []
    cur = None
    for ev in events:
        if ev["kind"] != "text":
            cur = None if ev["kind"] != "xobj" else cur
            if ev["kind"] == "path":
                cur = None
            continue
        a, b, c, d = ev["m"]
        h = (c * c + d * d) ** 0.5 or 1.0
        if cur is not None and cur["font"] == ev["font"] and all(abs(u - v) < 1e-6 for u, v in zip(cur["m"], ev["m"])):
            dx, dy = ev["x"] - cur["x_last"], ev["y"] - cur["y_last"]
            ux, uy = a / ((a * a + b * b) ** 0.5 or 1.0), b / ((a * a + b * b) ** 0.5 or 1.0)
            along = dx * ux + dy * uy
            across = -dx * uy + dy * ux
            if abs(across) < 0.05 * h and -0.01 * h <= along <= gap_factor * h * max(1, len(cur["last_s"])):
                cur["s"] += ev["s"]; cur["x_last"], cur["y_last"], cur["last_s"] = ev["x"], ev["y"], ev["s"]
                continue
        cur = dict(s=ev["s"], x=ev["x"], y=ev["y"], x_last=ev["x"], y_last=ev["y"], last_s=ev["s"], m=ev["m"],
                   font=ev["font"], seq=ev["seq"], fill=ev["fill"])
        runs.append(cur)
    return runs
