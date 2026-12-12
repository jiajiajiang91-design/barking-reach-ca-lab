# Public / licensed geodata layers on the 5 m grid (scripts 31–36)

Written 2026-12-08. Every number below is printed by a script into `checks/public_*`; nothing is typed in by hand.
Grid: `06_网格与起始状态/data/grid_cells.csv`, 6,843 cells, 5 m, EPSG:27700, outer edges E 548925–549250, N 182020–182785.

## How to re-run

```
cd 09_数据清洗与图层
D:/anaconda3/python.exe -X utf8 -I scripts/31_landfill.py
D:/anaconda3/python.exe -X utf8 -I scripts/32_lidar.py
D:/anaconda3/python.exe -X utf8 -I scripts/33_landline.py
D:/anaconda3/python.exe -X utf8 -I scripts/34_historic_maps_inventory.py
D:/anaconda3/python.exe -X utf8 -I scripts/35_bgs_points.py
D:/anaconda3/python.exe -X utf8 -I scripts/36_assemble_public.py      # needs 31, 32, 33 first
```

`scripts/public_lib.py` holds the shared helpers (grid loader, point-in-polygon, point-to-segment distance, GeoPackage
geometry decoder, plot). No random numbers, no network, no timestamps in outputs. A second full run reproduced all
36 output files byte for byte (SHA-256 compared). Each script writes `checks/public_22x_log.txt` with the SHA-256
and size of every input file and the size of every output.

## Outputs

| File | Content |
|---|---|
| `data/archive_public_cells.csv` | `cell_id` + 7 layer columns, raw values |
| `data/bgs_made_ground_points.csv` | 54 BGS records inside the grid bounding box, with `cell_id` |
| `checks/public_layer_summary.csv` | one row per layer: type, source, blanks, min / median / max or yes / no counts, by zone |
| `checks/public_part_*.csv` | per-source parts that 36 merges (they also hold three bookkeeping columns) |
| `checks/public_landfill_*`, `public_lidar_*`, `public_landline_*`, `public_historic_maps*`, `public_bgs_points*` | inventories, alignment checks, summaries, quick-look PNGs |

Coordinate handling, all sources: every source file already carries British National Grid coordinates (EPSG:27700),
so **no datum or projection conversion was made**. The OSGB36 Helmert + Transverse Mercator conversion mentioned
in the brief was not needed and is not implemented.

---

## Layer 1–3. EA Historic Landfill Sites

- **Source**: `01_资料/公开数据/ea_historic_landfill_bbox1km.geojson` (6 polygons; `"crs": {"name": "EPSG:27700"}`).
- **Attribute used verbatim**: `hld_ref = "EAHLD11427"`, `site_name = "Dagenham Dock"` (`site_add "Dagenham, Essex"`,
  `lic_hold "ARC Aggregates"`, `firstinput 1939-12-31`, `lastinput 1990-10-31`, `industrial "Yes"`, `special "Yes"`).
  All properties of all 6 polygons are copied to `checks/public_landfill_polygons.csv`.
- **Rule**: even-odd point-in-polygon on the cell centre.
- **Coordinates**: used as stored. Sanity check of the declared CRS: polygon area computed from the coordinates is
  95,886.9 m², the attribute `Shape__Area` is 95,886.89. The polygon has 16 vertices; its positional accuracy is not
  stated in the file.
- **Licence text in the file**: none. There are no top-level keys other than `type`, `crs`, `features`, and no
  property carries a data-licence or attribution statement (`lic_hold`, `lic_issue`, `lic_surren`, `licenced`,
  `nolicreq` describe the waste licence). The licence of the dataset could not be verified from the file.

| Column | Type | Result |
|---|---|---|
| `ea_hld_dagenham_dock` | yes / no | yes = **9** of 6,843 cells (Central 6, Breach 3) |
| `ea_hld_any` | yes / no | identical to the column above; only EAHLD11427 reaches the grid bounding box |
| `ea_hld_dagenham_dock_dist_m` | continuous | 0.00 / 135.94 / 321.44 m (min / median / max); median by zone: Breach 47.0, Central 121.0, North 211.1, Texaco 215.4 |

- **Known problem (main finding)**: the polygon is a strip east of the grid; its western edge runs along the grid's
  eastern edge (see `checks/public_landfill_dagenham_dock.png`). The 9 "yes" cells are all on that edge, 0.14–0.74 m
  inside the polygon line. 44 cell centres lie within 2.5 m of the line, 96 within 5 m, 211 within 10 m, so the
  yes / no layer depends on sub-metre details of a 16-vertex outline and is close to constant. None of the 144 holes
  of `holes_master.csv` falls inside the polygon.
- **Judgement call**: because of this, the distance column was added (not asked for). It uses the same polygon and
  nothing else.

## Layer 4–5. EA 1 m LIDAR composite DTM

- **Source**: `01_资料/公开数据/ea_lidar_composite_dtm_1m_site_bbox_wcs.tif`, 500 × 950 px, float32, all 475,000 pixels valid.
- **Georeferencing read from the tags** (tifffile): ModelTransformationTag 34264 = origin E 548850, N 182800, pixel
  1 m, no rotation; GeoKeyDirectoryTag 34735: ProjectedCSTypeGeoKey = 27700, GTRasterTypeGeoKey = 1 (PixelIsArea);
  GDAL_NODATA = −3.4028234663852886E38. Extent E 548850–549350, N 181850–182800.
- **Rule**: grid cell edges and pixel edges both fall on whole metres, so each cell takes exactly 25 whole pixels;
  no resampling. The script asserts this. All 6,843 cells are fully inside the raster.

| Column | Type | min / p5 / median / p95 / max | Notes |
|---|---|---|---|
| `lidar_dtm_mean_mOD` | continuous | −9.372 / 1.390 / 1.847 / 3.303 / 5.076 mOD | 23 cells below 0 mOD, 16 below −2 mOD; median by zone: Breach 2.62, Central 1.77, North 1.81, Texaco 1.99 |
| `lidar_dtm_range_m` | continuous | 0.006 / 0.038 / 0.120 / 0.399 / 11.341 m | 95 cells above 1 m, 24 above 3 m |

- **Alignment checks** (`checks/public_lidar_alignment.txt`):
  1. Pixels below −2 mOD: 420 px, pixel edges E 549114–549141, N 182238–182258, minimum −9.705 mOD. This matches
     the pump-shaft pit of folder 04 exactly. It shows the file is read the same way as before; it is not an
     independent position check.
  2. Land-Line label "Dagenham Breach" (id 29, E 549324.85, N 182665.85) lies on a flat surface at −0.324 mOD.
     The second label with the same text (id 41) lies on ground at 1.295 mOD. Coarse check only.
  3. Independent check: the edge of the largest connected area below 0 mOD (20,680 px; 624 edge pixels) against
     the Land-Line 2005 lines. The lines of `feat_code 0059` lie closest (median 1.90 m, 51 % of edge pixels within
     2 m; the code was picked by this number only). Shifting the edge by whole metres within ±10 m gives the lowest
     median, 1.85 m, at dE −1, dN −2; at 5 m shifts the median is 3.4–4.5 m, at 10 m 6.4–7.8 m. The DTM and the
     vector map therefore agree to about 2 m. No shift was applied.
- **Known problems**
  - The DTM shows the ground after demolition. 26 cells contain pit pixels (`checks/public_lidar_pit_cells.csv`);
    15 of them carry `structure_2019 = pump_station_shaft` in the grid, 11 do not. Without these 26 cells the mean
    ranges from 1.009 to 5.076 mOD (median 1.848).
  - The TIFF carries no product name or survey date. "LIDAR Composite DTM 2022, 1 m", the Open Government Licence
    and the ±15 cm RMSE vertical accuracy are taken from `01_资料/资料摘录/C_公开数据集查询说明.md`; that note
    also says the survey date feeding the composite at this site was not checked. None of this was verified here.
  - A range above about 1 m inside a 5 m cell marks a step (pit wall, stockpile edge, bund); the file does not
    say which.

## Layer 6–7. OS Land-Line.Plus (Digimap), labels of tanks

- **Source**: `06_前期场地分析/GIS数据/Download_Barking+Reach+OS_2985207/landline-historic_6402560/landline-historic_6402560.gpkg`.
  `contents_order_2985207.txt` prints: Product "OS Land-Line.Plus", Version "May 2005", Last Amended "5 May 2005",
  extent E 548807–549341, N 182086–182797. Licensed data (EDINA Digimap; the EULA PDFs in the folder were not read).
- **Reading**: `sqlite3` + own decoder of the GeoPackage geometry header and WKB (`public_lib.gpkg_geom`). All
  geometries decoded: 704 LineStrings, 125 Points, 58 name Points; `srs_id` 27700 in `gpkg_contents` and in every
  blob. No conversion.
- **Inventory**: `checks/public_landline_tables.csv`, `public_landline_feature_codes.csv`, `public_landline_labels.csv`,
  `public_landline_inventory.png`.
  - The package has **no table describing the codes**. Lines and points carry only a numeric `feat_code`.
  - Line codes (count): 0030 = 273, 0032 = 175, 0001 = 100, 0021 = 71, 0004 = 33, 0015 = 12, 0098 = 11, 0374 = 7,
    0376 = 7, 0059 = 5, 0043 = 5, 0079 = 3, 0052 = 1, 0035 = 1.
  - Point codes: 0321 = 100, 0027 = 6, 0397 = 6, 0049 = 4, 0400 = 4, 0026 = 3, 0057 = 2.
  - Label texts (58): Tank ×8, Tanks ×5, 1.2m ×6, WB ×4, Depot ×3, Chy ×2, Shelter ×2, L Twr ×2, ETL ×2,
    Dagenham Breach ×2, CHEQUERS LANE ×2, Boro Const & Ward Bdy ×2, CR ×2, and one each of Power Station, Power,
    Station, Works, El Sub Sta, Sub Sta, El, Conveyor, Conveyors, Path, BREACH LANE, BM 1.81m, BM 1.83m, BM 3.09m,
    1.8m, 1. 43 of the 58 anchors are inside the grid bounding box.
  - What the geometry shows without interpreting codes: 6 of the 8 "Tank" labels sit inside a closed ring, and all
    6 rings have `feat_code 0001`. The rings are near-circular (radius 8.3–8.9 m, 10.8–11.3 m, 12.1–12.6 m; areas
    230–477 m²). "Conveyor" / "Conveyors" are nearest to 0004 lines; "BM 3.09m" has a 0026 point and both "L Twr"
    labels have a 0057 point within 5 m.

| Column | Type | Definition | Result |
|---|---|---|---|
| `ll2005_dist_tank_label_m` | continuous | distance from the cell centre to the nearest label whose `text` is exactly `Tank` or `Tanks` (13 labels, anchor point as stored) | 0.64 / 61.98 / 169.66 m; 154 cells within 10 m, 800 within 25 m, 2,540 within 50 m; median by zone: North 40.5, Breach 55.3, Texaco 70.1, Central 74.3 |
| `ll2005_in_tank_ring` | yes / no | cell centre inside one of the 6 closed rings that enclose a `Tank` label (smallest closed LineString containing the label) | yes = 88 cells (North 56, Breach 32) |

- **Accuracy**: a label anchor is the text position, not the tank centre. For the 6 labels with a ring the anchor is
  2.2–4.4 m from the ring centre. For the 5 plural "Tanks" labels and the 2 "Tank" labels without a ring the offset
  is unknown. The positional accuracy of the vector data is not stated in the file.
- **Known problems**
  - Edge effect: 410 cell centres (Breach 277, Texaco 133) lie south of the ordered extent (N < 182086). Labels
    beyond that line are not in the file, so distances there can be too long.
  - `ll2005_in_tank_ring` covers 6 of the 13 labelled positions; "no" does not mean "no tank".
  - The label says "Tank" and nothing about contents, size or whether it is above ground.
  - `chg_date` values (read as YYMMDD) run from 700101 to 050808, later than the "5 May 2005" of the contents file.
    The 6 rings carry 050603 (four) and 940412 (two). The reading of the field and the mismatch are unresolved.
  - Whether these tanks still stood in 2019 is not in this file.

## BGS point table (no layer, no interpolation)

- **Source**: `04_BGS钻孔核对/data/bgs_holes.csv` (55 records; coordinates, precision and thickness copied
  as they stand; see folder 04 README for how they were read from the scans).
- **Rule**: keep records inside the grid bounding box; `cell_id` is the cell containing the point, empty if the
  point is in the box but on no cell.
- **Result** (`data/bgs_made_ground_points.csv`, `checks/public_bgs_points_summary.txt`): 54 records inside the box
  (1 outside: CTRL TLE01); 48 on a cell, 6 on no cell; 50 with `mg_thickness_m`, of which 46 on a cell, in 47
  distinct cells (EB12 and EB12A share R123C039: 1.0 and 1.7 m). Thickness on cells: 0.60 / 1.45 / 5.80 m; Breach
  n = 12, median 3.92; Central n = 28, median 1.20; North n = 6, median 1.50; Texaco n = 0.
- **Known problems**
  - The file holds more than the 1991/92 investigation: 41 Balfour Beatty 1991/92 records, plus CTRL 1989 (4 in the
    box, no thickness), Contract Barking East 1989 (5) and Pike Lane 1980 (4). All are kept, with the
    `investigation` column for filtering.
  - 9 records have precision "± 10 METRES"; 5 of them sit on a cell and their `cell_id` is not reliable at 5 m.
    Two pairs share identical coordinates (BHE1 / TPEP1, BHE3 / TPEP3).
  - `mg_thickness_m` for EB3 is 1.50; the log prints "1.50 (2.00 if the POSSIBLE MADE GROUND layer is included)"
    (kept in `mg_thickness_printed`).
  - All records predate the power station; folder 04 notes that the ground was reworked afterwards.

## Historical OS maps (inventory only)

`checks/public_historic_maps.csv` and `public_historic_maps_summary.txt`: 20 TIFFs in 7 folders. Nothing was
digitised and no pixel was read. Dates are those printed in `contents_order_2985207.txt`.

| Folder | Edition (contents file) | Published | Files | Pixel | Extent | Georeferencing |
|---|---|---|---|---|---|---|
| `cs_2500_1_natgrid_6402556` | 1:2500 County Series 1st Edition | Essex 1864; Kent 1895, 1894–95 | 6 (4 listed + 2 `-a` files not listed) | 0.1667 m, 6000 × 6000, 1-bit | 1 km tiles TQ4882, TQ4982 | .tfw + .tab + GeoTIFF tags |
| `cs_2500_2_natgrid_6402557` | 1:2500 County Series 1st Revision | 1897 | 4 | same | same | same |
| `cs_2500_3_natgrid_6402558` | 1:2500 County Series 2nd Revision | Essex 1916–19, 1916–20; Kent 1909 | 4 | same | same | same |
| `cs_2500_4_natgrid_6402559` | 1:2500 County Series 3rd Revision | Essex 1939–40; Kent 1933 | 3 | same | same | same |
| `ng_1250_5_6402561` | National Grid 1:1250 1st Edition | 1962 (4 tiles mosaicked) | 1 | 0.1059 m, 5046 × 6717, 8-bit palette | E 548806.90–549341.10, N 182085.96–182797.06 | .tfw + GeoTIFF tags |
| `ng_1250_6_6402562` | National Grid 1:1250 1st Revision | 1966, 1972, 1974, 1974 by tile | 1 | same | same | .tfw + GeoTIFF tags |
| `ng_2500_5_6402563` | National Grid 1:2500 1st Edition | 1963 (2 tiles mosaicked) | 1 | 0.2117 m, 2523 × 3359, 8-bit palette | E 548806.90–549341.10, N 182085.96–182797.16 | .tfw + pixel scale / tiepoint tags, no CRS keys |

- County Series tiles: the tile TQ4982 covers 77 % of the grid bounding box and TQ4882 23 %; both are needed. The
  .tfw and the GeoTIFF tags differ by up to 0.167 m (one pixel) at the corners. CRS in the tags: user-defined
  Transverse Mercator with the National Grid parameters, datum code 6277.
- National Grid mosaics cover 91 % of the grid bounding box (they stop at N 182086; the grid goes to N 182020).
- How well the County Series sheets were fitted to the National Grid is not stated in the files.

---

## Attempted and dropped

| Item | Why |
|---|---|
| (b) Distance to the nearest building / structure outline | Not built as a layer. The file gives no meaning for `feat_code`. The only support is indirect: all 6 rings around "Tank" labels are code 0001. My recollection that Land-Line code 0001 is "building outline" could not be checked offline and was not used. The distance to the nearest 0001 line is kept outside the cell table in `checks/public_landline_dist_fc0001_unverified.csv` (0.00 / 19.49 / 103.70 m) so the layer can be adopted in one step once the OS code list is checked. |
| Ring distance for "Tanks" (plural) labels | Which outlines a plural label names is not given. |
| A combined "ring or label" tank distance | Would mix two definitions in one column. |
| OSGB36 conversion | Not needed; every source is already in EPSG:27700. |
| Line density | Not wanted (brief). |
| Digitising historical maps, interpolating BGS thickness | Not wanted (brief). |
| Shifting the DTM by the best-fit (−1, −2) m | The gain (1.90 → 1.85 m median) is within what real change between survey dates can explain. |

## Not verified

- Meaning of every Land-Line `feat_code` and `text_code`.
- Reading of `chg_date`, and why it runs past May 2005.
- Data licence of the EA landfill file; positional accuracy of the EA polygon.
- Product year, survey date and vertical accuracy of the LIDAR file (taken from workpaper C, not from the file).
- Whether the tanks labelled in 2005 existed in 2019, and what they held.
- No comparison with contamination data was made; hole positions appear on the PNGs only as an overlay.
