# Convert the Group-4 .tif files written by 02_extract_scan_pages.py to 1-bit PNG and delete the .tif.
# libtiff's tiffcp decompresses first (PIL's own G4 loader crashes on this machine).
# Run: D:\anaconda3\python.exe 03_tif_to_png.py <dir>
import os, subprocess, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
TIFFCP = r"D:\anaconda3\Library\bin\tiffcp.exe"
d = sys.argv[1]
for f in sorted(os.listdir(d)):
    if not f.lower().endswith(".tif"):
        continue
    src = os.path.join(d, f)
    tmp = src[:-4] + "_unc.tif"
    subprocess.run([TIFFCP, "-c", "none", src, tmp], check=True)
    im = Image.open(tmp)
    im.load()
    im.convert("1").save(src[:-4] + ".png", optimize=True)
    im.close()
    os.remove(tmp)
    os.remove(src)
    print(f, "->", im.size)
