"""34  Inventory of the historical OS map rasters in the Digimap order (no digitising, no pixel values used).

Input : 06_前期场地分析/GIS数据/Download_Barking+Reach+OS_2985207/  (*.tif with *.tfw / *.tab side files, and
        contents_order_2985207.txt, which prints product, tile extent and publication date for each tile)
For every TIFF: product / edition and dates as printed in the contents file; image size; pixel size and extent
from the world file (.tfw) and, separately, from the GeoTIFF tags (ModelTransformationTag 34264, or
ModelPixelScaleTag 33550 + ModelTiepointTag 33922), read with tifffile; whether a MapInfo .tab exists; CRS as far
as the tags state it; overlap with the bounding box of the 5 m grid.
Only TIFF tags are read (page.asarray() is never called).

Output: checks/public_historic_maps.csv, checks/public_historic_maps_summary.txt, checks/public_historic_maps_log.txt

Run: D:/anaconda3/python.exe -X utf8 -I scripts/34_historic_maps_inventory.py
"""
import glob
import importlib.util
import os
import re
import warnings

import pandas as pd
import tifffile

_s = importlib.util.spec_from_file_location("public_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "public_lib.py"))
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)

log = L.Log("public_historic_maps_log.txt")
CONTENTS = os.path.join(L.DIGIMAP, "contents_order_2985207.txt")
log.input(CONTENTS)
log.input(L.GRID_CSV)

# ---- contents file: one block per folder, one sub-block per tile
folders = {}
for b in open(CONTENTS, encoding="utf-8", errors="replace").read().split("Folder:")[1:]:
    name = b.strip().split()[0]
    fo = {"product": re.search(r"Product:\s+(.+)", b).group(1).strip(),
          "order_extent": re.search(r"Extent:\s+(.+)", b).group(1).strip(), "tiles": {},
          "combined": bool(re.search(r"have been combined to create", b))}
    for tb in b.split("File Name:")[1:]:
        tname = tb.strip().split()[0]
        d = {"tile_extent": re.search(r"Extent:\s+(.+)", tb).group(1).strip(),
             "last_amended": re.search(r"Last Amended:\s+(.+)", tb).group(1).strip()}
        m = re.search(r"Publication Date:\s*(\d+)", tb)
        m1 = re.search(r"Publication Date Start:\s*(\d+)", tb)
        m2 = re.search(r"Publication Date End:\s*(\d+)", tb)
        d["publication"] = m.group(1) if m else (f"{m1.group(1)}-{m2.group(1)}" if m1 and m2 else "")
        d["survey_date"] = re.search(r"Survey Date:\s+(.+)", tb).group(1).strip()
        fo["tiles"][tname] = d
    folders[name] = fo
log("folders in contents file:", ", ".join(f"{k} ({v['product']}; {len(v['tiles'])} tiles)" for k, v in folders.items()))

g, origin = L.load_grid()
gb = L.grid_bbox(g)
log("grid bbox (outer cell edges): E %.0f-%.0f, N %.0f-%.0f" % (gb[0], gb[2], gb[1], gb[3]))


def overlap(ext):
    """Share of the grid bbox covered by extent (E min, N min, E max, N max)."""
    w = max(0.0, min(ext[2], gb[2]) - max(ext[0], gb[0]))
    h = max(0.0, min(ext[3], gb[3]) - max(ext[1], gb[1]))
    return w * h / ((gb[2] - gb[0]) * (gb[3] - gb[1]))


rows = []
tifs = sorted(glob.glob(os.path.join(L.DIGIMAP, "**", "*.tif"), recursive=True))
for f in tifs:
    log.input(f)
    relp = os.path.relpath(f, L.DIGIMAP).replace("\\", "/")
    folder = relp.split("/")[0]
    stem = os.path.splitext(os.path.basename(f))[0]
    fo = folders.get(folder)
    row = {"file": relp, "bytes": os.path.getsize(f), "product_edition(contents file)": fo["product"] if fo else ""}
    if fo and stem in fo["tiles"]:
        t = fo["tiles"][stem]
        row.update({"listed_in_contents_file": "yes", "publication_date(contents file)": t["publication"],
                    "last_amended(contents file)": t["last_amended"], "survey_date(contents file)": t["survey_date"],
                    "tile_extent(contents file)": t["tile_extent"]})
    elif fo and fo["combined"]:
        pubs = sorted({v["publication"] for v in fo["tiles"].values()})
        row.update({"listed_in_contents_file": "yes (mosaic of " + ", ".join(fo["tiles"]) + ")",
                    "publication_date(contents file)": "; ".join(f"{k}: {v['publication']}" for k, v in fo["tiles"].items()),
                    "last_amended(contents file)": "; ".join(sorted({v["last_amended"] for v in fo["tiles"].values()})),
                    "survey_date(contents file)": "; ".join(sorted({v["survey_date"] for v in fo["tiles"].values()})),
                    "tile_extent(contents file)": fo["order_extent"]})
    else:
        row.update({"listed_in_contents_file": "no"})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with tifffile.TiffFile(f) as t:
            p = t.pages[0]
            tags = {tag.code: tag.value for tag in p.tags.values()}
            gm = t.geotiff_metadata or {}
            row.update({"pages": len(t.pages), "width_px": p.imagewidth, "height_px": p.imagelength,
                        "bits_per_sample": p.bitspersample, "samples_per_pixel": p.samplesperpixel,
                        "photometric": p.photometric.name, "compression": p.compression.name})
    w, h = row["width_px"], row["height_px"]
    # world file: pixel size and the centre of the upper-left pixel
    tfw = os.path.splitext(f)[0] + ".tfw"
    if os.path.exists(tfw):
        A, D, B, E, C, F = [float(v) for v in open(tfw).read().split()[:6]]
        ext = (C - A / 2, F + E * h - E / 2, C + A * w - A / 2, F - E / 2)
        row.update({"tfw": "yes", "tfw_pixel_m": A, "tfw_rotation_terms": f"{D:g},{B:g}",
                    "tfw_e_min": round(ext[0], 3), "tfw_n_min": round(ext[1], 3), "tfw_e_max": round(ext[2], 3),
                    "tfw_n_max": round(ext[3], 3), "tfw_share_of_grid_bbox": round(overlap(ext), 3)})
    else:
        row["tfw"] = "no"
    tab = os.path.splitext(f)[0] + ".tab"
    row["tab"] = "yes" if os.path.exists(tab) else "no"
    if row["tab"] == "yes":
        txt = open(tab, encoding="latin-1").read()
        m = re.search(r"CoordSys.*", txt)
        row["tab_coordsys"] = m.group(0).strip() if m else ""
        row["tab_control_points"] = " ".join(re.findall(r"\(\d+,\d+\)\s*\(\d+,\d+\)", txt))
    # GeoTIFF tags
    geo = [c for c in (33550, 33922, 34264, 34735, 34736, 34737) if c in tags]
    row["geotiff_tags_present"] = ";".join(str(c) for c in geo) if geo else "none"
    if 34264 in tags:
        mt = [float(v) for v in tags[34264]]
        px, py = mt[0], -mt[5]
        ext = (mt[3], mt[7] - py * h, mt[3] + px * w, mt[7])
        row.update({"gtiff_source": "ModelTransformationTag", "gtiff_pixel_x_m": px, "gtiff_pixel_y_m": py,
                    "gtiff_rotation_terms": f"{mt[1]:g},{mt[4]:g}"})
    elif 33550 in tags and 33922 in tags:
        sc, tp = tags[33550], tags[33922]
        px, py = float(sc[0]), float(sc[1])
        e0, n0 = float(tp[3]) - float(tp[0]) * px, float(tp[4]) + float(tp[1]) * py
        ext = (e0, n0 - py * h, e0 + px * w, n0)
        row.update({"gtiff_source": "ModelPixelScale+ModelTiepoint", "gtiff_pixel_x_m": px, "gtiff_pixel_y_m": py,
                    "gtiff_rotation_terms": "0,0"})
    else:
        ext = None
    if ext:
        row.update({"gtiff_e_min": round(ext[0], 3), "gtiff_n_min": round(ext[1], 3), "gtiff_e_max": round(ext[2], 3),
                    "gtiff_n_max": round(ext[3], 3), "gtiff_share_of_grid_bbox": round(overlap(ext), 3)})
    row["crs_stated_in_geotiff_keys"] = (
        "EPSG:%s" % gm["ProjectedCSTypeGeoKey"].value if getattr(gm.get("ProjectedCSTypeGeoKey"), "value", 32767) != 32767
        else ("user-defined Transverse Mercator with the British National Grid parameters, datum code %s"
              % gm.get("GeogGeodeticDatumGeoKey") if gm.get("ProjCoordTransGeoKey") is not None
              else "none (no GeoKeyDirectory)"))
    if gm:
        row["gtiff_keys"] = "; ".join(f"{k}={getattr(v, 'name', v)}" for k, v in gm.items()
                                      if k not in ("ModelTransformation", "ModelPixelScale", "ModelTiepoint"))
    if ext and row["tfw"] == "yes":
        row["tfw_vs_gtiff_max_corner_difference_m"] = round(max(
            abs(row["tfw_e_min"] - row["gtiff_e_min"]), abs(row["tfw_n_min"] - row["gtiff_n_min"]),
            abs(row["tfw_e_max"] - row["gtiff_e_max"]), abs(row["tfw_n_max"] - row["gtiff_n_max"])), 3)
    rows.append(row)

inv = pd.DataFrame(rows)
out = os.path.join(L.CHECKS, "public_historic_maps.csv")
inv.to_csv(out, index=False, encoding="utf-8-sig")

S = [f"TIFF files found: {len(inv)} in {inv.file.str.split('/').str[0].nunique()} folders; folders in the contents file: {len(folders)} "
     f"(one of them is the Land-Line GeoPackage, which has no TIFF)",
     "world file present: " + ", ".join(f"{k}={v}" for k, v in inv.tfw.value_counts().items())
     + " | .tab present: " + ", ".join(f"{k}={v}" for k, v in inv.tab.value_counts().items())
     + " | GeoTIFF tags present: " + ", ".join(f"{k}={v}" for k, v in inv.geotiff_tags_present.value_counts().items()),
     "files not listed in the contents file: " + (", ".join(inv.file[inv.listed_in_contents_file == "no"]) or "none"),
     ""]
for folder, grp in inv.groupby(inv.file.str.split("/").str[0], sort=True):
    S.append(f"{folder}: {grp['product_edition(contents file)'].iloc[0]}")
    for _, r in grp.iterrows():
        gt = (f"GeoTIFF px {r.gtiff_pixel_x_m:.6f} x {r.gtiff_pixel_y_m:.6f} m, extent E {r.gtiff_e_min:.2f}-{r.gtiff_e_max:.2f}, "
              f"N {r.gtiff_n_min:.2f}-{r.gtiff_n_max:.2f}" if pd.notna(r.get("gtiff_pixel_x_m")) else "no GeoTIFF georeferencing tags")
        S.append(f"  {r.file.split('/', 1)[1]}: published {r['publication_date(contents file)'] if pd.notna(r['publication_date(contents file)']) else '(not listed)'}; "
                 f"{r.width_px} x {r.height_px} px, {r.bits_per_sample}-bit {r.photometric}, {r.compression}; "
                 f"tfw px {r.tfw_pixel_m:.6f} m, extent E {r.tfw_e_min:.2f}-{r.tfw_e_max:.2f}, N {r.tfw_n_min:.2f}-{r.tfw_n_max:.2f}, "
                 f"covers {r.tfw_share_of_grid_bbox:.0%} of the grid bbox; tab {r.tab}; {gt}; CRS in GeoTIFF keys: {r.crs_stated_in_geotiff_keys}"
                 + (f"; tfw vs GeoTIFF corners differ by up to {r.tfw_vs_gtiff_max_corner_difference_m} m"
                    if pd.notna(r.get("tfw_vs_gtiff_max_corner_difference_m")) else ""))
out_sum = os.path.join(L.CHECKS, "public_historic_maps_summary.txt")
open(out_sum, "w", encoding="utf-8", newline="\n").write("\n".join(S) + "\n")
for s in S:
    log(s)
log.output(out)
log.output(out_sum)
