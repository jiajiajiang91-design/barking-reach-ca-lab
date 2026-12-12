"""41  Copy Figure 2 of Arup (2021), 'Locations with black, ashy Made Ground', out of the PDF without resampling.

Source: 01_资料/规划申请/21-00903-AOD_规划条件9a附件/GCRA_InitialRemediationStrategy_Seg001.pdf, PDF page 28 (printed page 21).
The page holds two embedded images: the map (433 x 839 pixels, RGB) and its legend (164 x 178).
Output: checks/black_ash_work/figure2_map.ppm, figure2_legend.ppm (binary PPM, the stored samples unchanged).

Run with the interpreter that has pypdf:
  C:/Users/jiang/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8 -I scripts/41_black_ash_extract.py
"""
import os
import pypdf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
WORK = os.path.join(ROOT, "checks", "black_ash_work")
os.makedirs(WORK, exist_ok=True)
page = pypdf.PdfReader(os.path.join(BASE, "01_资料/规划申请/21-00903-AOD_规划条件9a附件", "GCRA_InitialRemediationStrategy_Seg001.pdf")).pages[27]
xo = page["/Resources"]["/XObject"]
for name, out in (("/Image397", "figure2_map.ppm"), ("/Image396", "figure2_legend.ppm")):
    o = xo[name].get_object()
    w, h = int(o["/Width"]), int(o["/Height"])
    assert str(o["/ColorSpace"]) == "/DeviceRGB" and int(o["/BitsPerComponent"]) == 8
    data = o.get_data()
    assert len(data) == w * h * 3
    with open(os.path.join(WORK, out), "wb") as f:
        f.write(b"P6\n%d %d\n255\n" % (w, h) + data)
    print(out, w, h)
