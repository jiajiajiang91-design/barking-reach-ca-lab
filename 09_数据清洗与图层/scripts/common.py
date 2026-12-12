"""Shared paths and readers for folder 09. Reads folders 02, 03, 06, 07 only; never writes to them."""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(ROOT)
D_MEASURED = os.path.join(BASE, "02_实测数据提取", "data")
D_HOLES = os.path.join(BASE, "03_孔位定位核实", "data")
D_GRID = os.path.join(BASE, "06_网格与起始状态")
D_SITE = os.path.join(BASE, "07_场地污染全貌")
DATA = os.path.join(ROOT, "data")
CHECKS = os.path.join(ROOT, "checks")
FIGS = os.path.join(ROOT, "figures")
for p in (DATA, CHECKS, FIGS):
    os.makedirs(p, exist_ok=True)
ZONES = ["North", "Central", "Texaco", "Breach"]
CELL = 5.0


class Log:
    def __init__(self, name):
        self.f = open(os.path.join(CHECKS, name), "w", encoding="utf-8")

    def __call__(self, *a):
        s = " ".join(str(x) for x in a)
        print(s)
        self.f.write(s + "\n")


def read_long():
    """Phase 1 soil results, one row per sample x determinand, as printed in the Arup 2021 report (folder 02)."""
    d = pd.read_csv(os.path.join(D_MEASURED, "phase1_soil_long.csv"), dtype={"value_raw": str}, keep_default_na=False,
                    na_values={"value_num": [""], "below_lod": [""], "depth_m": [""], "depth_mOD": [""]})
    d["value_raw"] = d.value_raw.str.strip()
    return d


def read_samples():
    return pd.read_csv(os.path.join(D_MEASURED, "phase1_samples.csv"))


def hole_table():
    """Hole coordinates (folder 03), Arup zone and 5 m grid cell (folder 06)."""
    h = pd.read_csv(os.path.join(D_HOLES, "holes_master.csv"))
    h = h[h.phase == "P1"][["hole_id", "easting", "northing", "coord_source", "coord_sigma_m"]]
    z = pd.read_csv(os.path.join(D_GRID, "checks", "grid_zone_vs_hole_zone.csv"))[["hole_id", "grid_zone"]]
    h = h.merge(z, on="hole_id", how="left").rename(columns={"grid_zone": "zone"})
    g = pd.read_csv(os.path.join(D_GRID, "data", "grid_cells.csv"))[["cell_id", "easting", "northing"]]
    key = {(round(e, 1), round(n, 1)): c for c, e, n in zip(g.cell_id, g.easting, g.northing)}
    ce = np.floor(h.easting / CELL) * CELL + CELL / 2
    cn = np.floor(h.northing / CELL) * CELL + CELL / 2
    h["cell_id"] = [key.get((round(a, 1), round(b, 1)), "") for a, b in zip(ce, cn)]
    return h


def criteria():
    """Screening values already held in folders 02 and 07 (nothing new is introduced here)."""
    c4 = pd.read_csv(os.path.join(D_MEASURED, "c4sl_values.csv"))
    c4 = c4[c4.value_type == "final C4SL"]
    oc = pd.read_csv(os.path.join(D_SITE, "data", "other_criteria.csv"))
    out = {}
    for key, sub in (("As", "Arsenic"), ("Pb", "Lead"), ("BaP", "Benzo(a)pyrene")):
        out[key] = {"POSpark": float(c4[(c4.substance == sub) & (c4.land_use == "POSpark")].value.iloc[0]),
                    "commercial": float(c4[(c4.substance == sub) & (c4.land_use == "commercial")].value.iloc[0])}
    for key, ind in (("CN", "Total cyanide"), ("BaA", "Benzo(a)anthracene"), ("BbF", "Benzo(b)fluoranthene"),
                     ("DBA", "Dibenz(a,h)anthracene"), ("PCB118", "PCB 118")):
        out[key] = {"Arup commercial GAC": float(oc[oc.indicator == ind].value.iloc[0])}
    return out


# indicator key, printed determinand (regex on the determinand name), label for figures, unit
INDICATORS = [
    ("As", r"^Arsenic \(aqua regia extractable\)$", "Arsenic", "mg/kg"),
    ("Pb", r"^Lead \(aqua regia extractable\)$", "Lead", "mg/kg"),
    ("BaP", r"^Benzo\(a\)pyrene$", "Benzo(a)pyrene", "mg/kg"),
    ("CN", r"^Total Cyanide$", "Total cyanide", "mg/kg"),
    ("BaA", r"^Benzo\(a\)anthracene$", "Benzo(a)anthracene", "mg/kg"),
    ("BbF", r"^Benzo\(b\)fluoranthene$", "Benzo(b)fluoranthene", "mg/kg"),
    ("DBA", r"^Di-benzo\(a,h\)anthracene$", "Dibenz(a,h)anthracene", "mg/kg"),
    ("PCB118", r"^PCB Congener 118$", "PCB 118", "mg/kg"),
]
TPH_IDS = ["A073", "A084"]      # aliphatic EC5-EC44 + aromatic EC5-EC44: the two rows chosen in folder 02. A part below its detection
#                                 limit enters at the limit (as in folder 07; folder 02 counts it as 0)
GENERAL = [("pH", "A009", "pH", "pH units"), ("TOC", "A014", "Total organic carbon", "%"), ("moisture", "A002", "Moisture content", "%")]
LABEL = {k: lab for k, _, lab, _ in INDICATORS}
LABEL.update({"TPH": "Total petroleum hydrocarbons", "asb_pct": "Asbestos (quantified)", "asb_detected": "Asbestos detected",
              "pH": "pH", "TOC": "Total organic carbon", "moisture": "Moisture content", "depth_m": "Sample depth"})
