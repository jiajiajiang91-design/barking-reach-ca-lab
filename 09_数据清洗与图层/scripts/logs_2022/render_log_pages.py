# minimal vector renderer: pages here only use m l c h f f* S n W W* q Q cm rg RG w J j M Do
import sys
import cairo
from pypdf import PdfReader

_cache = {}
def render(src, pn, out, scale=3.0, crop=None):
    if src not in _cache: _cache[src] = PdfReader(src)
    p = _cache[src].pages[pn-1]
    W, H = float(p.mediabox.width), float(p.mediabox.height)
    data = p.get_contents().get_data().decode("latin-1")
    x0, y0, x1, y1 = crop if crop else (0, 0, W, H)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, int((x1-x0)*scale), int((y1-y0)*scale))
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(1, 1, 1); ctx.paint()
    ctx.scale(scale, scale); ctx.translate(-x0, -y0)
    ctx.transform(cairo.Matrix(1, 0, 0, -1, 0, H))
    fill = [(0, 0, 0)]; stroke = [(0, 0, 0)]
    pend = [None]
    unknown = set()
    def ops():
        a = []
        for tok in data.split():
            if tok.startswith("/"):
                a.append(tok); continue
            try:
                a.append(float(tok))
            except ValueError:
                yield tok, a
                a = []
    def doclip():
        if pend[0] is not None:
            ctx.set_fill_rule(pend[0]); ctx.clip_preserve(); pend[0] = None
    for op, a in ops():
        if op == "m": ctx.move_to(*a)
        elif op == "l": ctx.line_to(*a)
        elif op == "c": ctx.curve_to(*a)
        elif op == "h": ctx.close_path()
        elif op == "re": ctx.rectangle(*a)
        elif op in ("f", "f*", "F"):
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD if op == "f*" else cairo.FILL_RULE_WINDING)
            ctx.set_source_rgb(*fill[-1]); ctx.fill_preserve()
            doclip(); ctx.new_path()
        elif op == "S":
            ctx.set_source_rgb(*stroke[-1]); ctx.stroke_preserve()
            doclip(); ctx.new_path()
        elif op == "n":
            doclip(); ctx.new_path()
        elif op == "W*": pend[0] = cairo.FILL_RULE_EVEN_ODD
        elif op == "W": pend[0] = cairo.FILL_RULE_WINDING
        elif op == "q":
            ctx.save(); fill.append(fill[-1]); stroke.append(stroke[-1])
        elif op == "Q":
            ctx.restore()
            if len(fill) > 1: fill.pop(); stroke.pop()
        elif op == "cm": ctx.transform(cairo.Matrix(*a))
        elif op == "rg": fill[-1] = tuple(a)
        elif op == "RG": stroke[-1] = tuple(a)
        elif op == "g": fill[-1] = (a[0],)*3
        elif op == "G": stroke[-1] = (a[0],)*3
        elif op == "w": ctx.set_line_width(max(a[0], 0.3))
        elif op in ("J", "j", "M", "d", "gs", "i", "ri"): pass
        elif op == "Do":
            ctx.save(); ctx.rectangle(0, 0, 1, 1); ctx.set_source_rgb(0.9, 0.9, 0.9); ctx.fill(); ctx.restore()
        else:
            unknown.add(op)
    surf.write_to_png(out)
    return unknown, (W, H)

if __name__ == "__main__":
    src, pn, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    scale = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
    crop = [float(x) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else None
    print(render(src, pn, out, scale, crop))
