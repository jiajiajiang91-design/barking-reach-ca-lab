# Make a viewing copy of a page image: optional rotate, crop (fractions x0 y0 x1 y1), resize to max side.
# Run: D:\anaconda3\python.exe 04_view_crop.py in.(png|jpg|tif|ppm) out.png [maxside] [x0 y0 x1 y1] [rot_ccw_deg]
# Group-4 TIFFs are first rewritten uncompressed with libtiff's tiffcp (PIL's own G4 loader crashes on this machine).
import os, subprocess, sys, tempfile
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
TIFFCP = r"D:\anaconda3\Library\bin\tiffcp.exe"
src, dst = sys.argv[1], sys.argv[2]
maxside = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
tmp = None
if src.lower().endswith(".tif"):
    tmp = os.path.join(tempfile.gettempdir(), "viewcrop_%d.tif" % os.getpid())
    subprocess.run([TIFFCP, "-c", "none", src, tmp], check=True)
    im = Image.open(tmp)
    im.load()
    im = im.convert("L")
else:
    im = Image.open(src).convert("L")
if len(sys.argv) > 8 and int(sys.argv[8]):
    im = im.rotate(int(sys.argv[8]), expand=True)
if len(sys.argv) > 7:
    x0, y0, x1, y1 = [float(v) for v in sys.argv[4:8]]
    w, h = im.size
    im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
w, h = im.size
s = maxside / max(w, h)
if s < 1:
    im = im.resize((int(w * s), int(h * s)), Image.LANCZOS)
im.save(dst)
if tmp and os.path.exists(tmp):
    os.remove(tmp)
print(dst, im.size)
