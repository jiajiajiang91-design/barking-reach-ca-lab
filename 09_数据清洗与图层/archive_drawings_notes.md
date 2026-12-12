# Archive drawing layers on the 5 m grid (scripts 21–28)

Written 2026-12-08. Scope: per-cell layers that record documented human disturbance of the ground, read from
drawings already on disk. Output table: `data/archive_drawings_cells.csv` (6,843 rows, one per cell of
`06_网格与起始状态/data/grid_cells.csv`, EPSG:27700). Values are the raw classes printed on the drawings;
nothing is normalised or one-hot encoded. No contamination data is used anywhere in these scripts.

The source drawings are copyrighted (Arup 2019; Balfour Beatty Projects & Engineering Limited 1992). The overlay
PNGs in `checks/` reproduce parts of them and are for verification only, not for publication.

## 1. How to re-run

```
"C:/Users/jiang/AppData/Local/Python/pythoncore-3.14-64/python.exe" -X utf8 -I scripts/21_extract_pages.py   (pypdf 6.12.1)
D:/anaconda3/python.exe -X utf8 -I scripts/22_stitch_and_preview.py
D:/anaconda3/python.exe -X utf8 -I scripts/23_register_arup.py
D:/anaconda3/python.exe -X utf8 -I scripts/24_d04_excavation_depth.py
D:/anaconda3/python.exe -X utf8 -I scripts/25_d06_former_land_use.py
D:/anaconda3/python.exe -X utf8 -I scripts/26_d05_current_structures.py
D:/anaconda3/python.exe -X utf8 -I scripts/27_bb17_fill_age.py
D:/anaconda3/python.exe -X utf8 -I scripts/28_assemble_drawings.py
```

`drawings_lib.py` (shared helpers) and `ccitt.py` (CCITT Group 4 decoder) are imported by the others.
No random numbers, no network. The whole chain was run twice in this order; `data/archive_drawings_cells.csv`
was byte-identical both times (sha256 `967cbaf5180718a9...`, also written to `checks/drawings_run_log.txt`).

Read-only inputs outside this folder:

| input | used for |
|---|---|
| `01_资料/规划申请/20-01094-FULL_规划申请附件/PRA_002.pdf` pp1-4 | Arup Drawings 3-6 |
| `01_资料/规划申请/20-01094-FULL_规划申请附件/PRA_003.pdf` pp1-4 | Arup Drawings 7-10 |
| `01_资料/规划申请/20-01094-FULL_规划申请附件/PRA_012.pdf` pp16-19 | Balfour Beatty 1992 scans |
| `03_孔位定位核实/scripts/pdfwalk.py`, `rasterlib.py` | PDF content-stream walker, fit functions |
| `03_孔位定位核实/work/vector/AGI_p6.json`, `checks/routeD_fit_summary.json` | site boundary polyline already registered to BNG |
| `03_孔位定位核实/data/holes_master.csv` | 2019-21 hole positions drawn on the overlays |
| `04_BGS钻孔核对/data/bgs_holes.csv` | BGS log coordinates for the registration check |
| `06_网格与起始状态/data/grid_cells.csv` | the grid |

Typed by hand (both read by eye from the scan, PRA_012.pdf p17): `data_input/drawings_bb17_gridlines.csv`
(printed grid-line values and approximate pixel positions) and `data_input/drawings_bb17_legend_boxes.csv`
(legend text and the pixel boxes of the legend symbols). No polygon was traced by hand for any layer.
All Arup legend keys (class label and colour) are read by script from the vector legend of each PDF page.

## 2. Registration

### 2.1 Arup drawings (PRA_002, PRA_003)

The drawings state "Coordinate System: British National Grid" but carry no grid ticks. Each page is an ArcMap
export: the map frame is one raster cut into 42 strips (stitched to 5124 x 4324 px, strip positions taken from the
PDF), while legend, labels and the red "Site boundary" polyline are vector.

Method (`23_register_arup.py`): the "Site boundary" polyline has the same 42 vertices on every drawing and on
Arup Drawing 1 of `255788_AdditionalGI_Buildings.pdf` p6, which folder 03 registered to BNG from 16 tabulated
borehole coordinates (similarity, RMSE 0.107 m). The 42 vertices in BNG are the control points; a 4-parameter
similarity is fitted from page points to BNG.

| frame | drawings | boundary residual RMSE | max | scale found (nominal) |
|---|---|---|---|---|
| 1:3,000 | 3, 4, 5, 7, 8, 9, 10 (boundary identical to < 0.002 pt on all) | 0.129 m | 0.214 m | 1.058814 m/pt (1.058333) |
| 1:4,250 | 6 | 0.145 m | 0.257 m | 1.499893 m/pt (1.499306) |

These residuals only show that the polyline has the same shape on the drawings. The accuracy against the ground
is tested separately:

* Points not used in the fit: the historical hole symbols on Drawing 3 (vector marker glyphs; centre taken from
  the glyph outline in the embedded font) against the coordinates printed on the BGS logs (precision "± METRE"
  rows, matched by hole name). 39 holes match; 5 have a displaced label and are left out. For the other 34:
  mean dE -0.29 m, mean dN +0.89 m, RMSE 1.64 m, median 1.06 m, 90th percentile 2.70 m, max 3.59 m (EB11),
  none above 5 m. This figure includes Arup's own plotting of the historical holes and the 1 m rounding of the
  BGS coordinates, so it is an upper bound for the registration error.
  Table: `checks/drawings_registration_arup_d03_holes.csv`; picture: `checks/drawings_d03_overlay_bgs_holes.png`
  (the Drawing 3 symbols are vector and are not part of the raster shown there; the circles are their computed centres).
* All 6,843 grid cell centres fall inside the registered boundary (the grid was built in folder 06 from a different
  drawing, Arup Drawing 50 "Site zones").
* The 1:4,250 frame (Drawing 6) has no hole symbols and so no point check of its own. Indirect check: the
  "Infilled land" hatch read from Drawing 6 and from Drawing 7 (1:3,000 frame) gives the same yes/no value in
  6,743 of 6,843 cells (98.54 %).

Conclusion: registration error of the Arup layers is below one cell (5 m), about 1-2 m on the evidence above.

### 2.2 Balfour Beatty plan (PRA_012.pdf p17)

Bilevel scan, 2480 x 3508 px, CCITT Group 4. The Anaconda libtiff build crashes on Group 4 data, so the page is
decoded by `ccitt.py` (own implementation of T.6). Internal checks passed: every row ends at column 2480,
3508 rows, end-of-block code found. It was not compared with a second decoder.

Method (`27_bb17_fill_age.py`): the plan prints National Grid lines, 7 northings (182100 ... 182700) and
4 eastings (549000 ... 549300). Each line is located on the scan by script (bands along the line, straight-run
pixels, straight line through the band positions that agree within 2 px). The 28 intersections are the control
points for a 6-parameter affine fit.

* Affine RMSE 0.612 m, max 1.356 m; pixel size 0.2403 x 0.2370 m. (A 4-parameter similarity gives RMSE 1.63 m;
  the two axes of the scan differ in scale by 1.4 %, hence the affine.)
* Each grid line left out in turn and its intersections predicted from the others: RMSE 0.785 m, max 2.181 m
  (56 predictions).
* Tables: `checks/drawings_bb17_gridline_fit.csv`, `checks/drawings_bb17_control_residuals.csv`,
  `checks/drawings_bb17_registration.json`.

Known weakness: the northing lines are drawn as short dashes and are found in only 5-9 of 8-10 bands; their
fitted slopes range from 0.00 to 0.34 degrees, while the four easting lines agree with each other (-0.52 to
-0.59 degrees). A slope error of 0.3 degrees moves a line end by about 1.2 m. No hole positions were used to check
this registration (the hole-location plan on p16 was not registered). On the overlay the 2019 Arup boundary lies
on the plan's own site boundary along Chequers Lane and the north edge; this was judged by eye only.

## 3. From pixels to cells

Every pixel centre of the registered raster is converted to BNG and assigned to the grid cell that contains it
(cells are 5 x 5 m squares around the centres in `grid_cells.csv`). Per cell the pixels of each class are counted
(median 702 pixels per cell on the 1:3,000 frame, 441 on the BB scan; about 340 on the 1:4,250 frame, from its
pixel size of 0.270 m). The cell value is given by a majority rule
stated per layer; the pixel share is written next to it so that another threshold can be applied later.

## 4. Layers

Columns of `data/archive_drawings_cells.csv`:

| column | type | source | meaning |
|---|---|---|---|
| `d4_excav_depth_m` | ordered (0, 0.5, 1, 3, 5, 14) | Arup Drawing 4 | depth class held by most pixels of the cell; 0 = not inside a mapped excavation |
| `d4_excav_frac` | continuous 0-1 | Arup Drawing 4 | share of the cell inside any mapped excavation |
| `d4_excav_depth_max_m` | ordered | Arup Drawing 4 | deepest class that covers at least 10 % of the cell |
| `d5_structure` | category | Arup Drawing 5 | legend class of the 2019 structure fill, if fills cover at least half of the cell |
| `d5_structure_frac` | continuous 0-1 | Arup Drawing 5 | share of the cell covered by any structure fill |
| `d6_landuse` | category | Arup Drawing 6 | historic land-use class, if tints cover at least half of the cell |
| `d6_landuse_tint_frac` | continuous 0-1 | Arup Drawing 6 | share of the cell with any land-use tint |
| `d6_infilled` | yes-no | Arup Drawing 6 | 1 = at least half of the cell inside the "Infilled land" hatch |
| `d6_infilled_frac` | continuous 0-1 | Arup Drawing 6 | share of the cell inside the hatch area |
| `d6_hatch_any` | yes-no | Arup Drawing 6 | 1 = any "Infilled land" hatch in the cell, including strips narrower than a cell |
| `d6_rail_1916`, `d6_rail_1939`, `d6_rail_1966` | yes-no | Arup Drawing 6 | 1 = cell crossed by a "Historic railway lines" line of that year |
| `bb_fill_age` | category (coarse) | BB 16152-10-BB-896 | hatch class "1st RECLAIMED ..." held by most pixels of the cell |
| `bb_fill_age_frac` | continuous 0-1 | BB 16152-10-BB-896 | pixel share of that class |
| `bb_excav_2_4m` | yes-no | BB 16152-10-BB-896 | 1 = at least half of the cell is solid black (legend "EXCAVATION DEPTHS 2-4m") |
| `bb_excav_2_4m_frac` | continuous 0-1 | BB 16152-10-BB-896 | share of solid black |

"0", "none" and "no" mean "not shown on this drawing". They do not mean that the ground is undisturbed.
Cells per class for every layer: `checks/drawings_class_counts.csv`.

### 4.1 Foundation excavation depth (Arup Drawing 4)

* Source: `PRA_002.pdf` p2. Title block as printed: Project Title "Barking Power Station"; Drawing Title
  "Foundation excavation depths for Barking Power Station"; "Scale at A3 1:3,000"; "Drawing 4"; Rev "F1",
  "2019-08-20"; "Arup Job No 268951-00"; plot stamp "20/08/2019 14:25:41".
* Legend, verbatim: "Site boundary"; "Areas excavated for power station foundations (m)" with five patches
  "0.5", "1.0", "3.0", "5.0", "14.0".
* Registration: 1:3,000 frame, section 2.1.
* Reading: colour. The five legend colours are read from the vector patches: 0.5 (255,240,250), 1.0 (255,206,241),
  3.0 (255,171,236), 5.0 (255,102,220), 14.0 (203,102,181). Pixel measure m = (R+B)/2 - G; class limits are the
  midpoints between the legend values (6.25, 27.25, 58.25, 112.75); 3.0 and 14.0 are separated on the red channel
  (R < 229 = 14.0). A 5 x 5 pixel majority filter (about 1 m) removes JPEG noise.
* Check: the drawing carries 20 vector depth labels ("0.5m" ... "14.0m"); the class read under each label equals
  the label in 20 of 20 cases (`checks/drawings_d04_label_check.csv`).
* Cells (majority): 0 = 4,974; 0.5 = 973; 1.0 = 444; 3.0 = 162; 5.0 = 227; 14.0 = 63.
  Cells (deepest class covering at least 10 %): 0 = 4,718; 0.5 = 1,065; 1.0 = 496; 3.0 = 209; 5.0 = 281; 14.0 = 74.
* Known problems: 1.9 % of the tinted pixels of the map frame lie outside the grid cells (excavation areas that
  reach past the grid edge). The drawing gives depth classes only, no dates and no source for the depths.
* Overlay: `checks/drawings_d04_overlay.png`.

### 4.2 Structures present in 2019 (Arup Drawing 5)

* Source: `PRA_002.pdf` p3. Drawing Title "Potential sources related to current land uses"; "Scale at A3 1:3,000";
  "Drawing 5"; Rev "F1", "2019-08-22"; plot stamp "22/08/2019 16:50:18". Note printed on the drawing:
  "Data from BAK/KCMM/SL/0/AD100/00/064 - Distillate pipes drawing - IPPC application and
  BAK/KCMM/SL/X/AD100/00/001 - BPS Site Layout and Services.dwg".
* Legend, verbatim: "Site boundary"; "Power station structures"; "Fuel pumping station"; "Oil store"; "Chemical storage";
  "Hazardous waste store"; "Electricity substations"; "Transformer or generator bunds"; "Transformers or generators";
  "Cooling water underground pipes"; "Cooling water tunnel"; group "Water": "Reserve feed water tank", "Demin water tanks",
  "Effluent tanks", "Raw water tank"; group "Chemical": "Chemical tanks", "Chemical tank bunds"; group "Fuel or oil":
  "Fuel or oil tanks", "Fuel or oil tank bunds", "External plant: fuel distillate transfer and lube oil skids,";
  group "Fuel/oil": "Fuel distillate pipeline" (two line entries). The grouping under the four headings is taken
  from the position of the text runs. The entry "External plant ... skids," ends with a comma on the drawing; no
  continuation is printed.
* Registration: 1:3,000 frame, section 2.1.
* Reading: colour. A pixel takes the nearest legend colour if every channel is within 12 of it; a 3 x 3 opening
  removes isolated matches on the aerial photograph. Key: `checks/drawings_d05_legend_key.csv`.
* Cells: none 5,552; Power station structures 855; Fuel or oil tank bunds | External plant: fuel distillate transfer
  and lube oil skids, 206; Transformer or generator bunds 44; Fuel or oil tanks 39; Raw water tank 35; Chemical
  storage 33; Chemical tanks 27; Demin water tanks 18; Electricity substations 15; Transformers or generators 10;
  Effluent tanks 6; Hazardous waste store 2; Chemical tank bunds 1. Three legend classes are found as pixels but
  never fill half a cell: Fuel pumping station, Oil store, Reserve feed water tank.
* Known problems: "Fuel or oil tank bunds" (255,181,181) and "External plant ..." (255,190,190) differ by 9 in two
  channels, less than the tolerance, and are merged into one class. "Cooling water underground pipes" is a hatch
  symbol on a grey (225,225,225) patch that also matches the washed-out aerial photograph; it is not extracted.
  Line items (cooling water tunnel, fuel distillate pipelines) are not extracted. The layer shows the footprint of
  structures standing in 2019, not the depth of their foundations.
* Overlay: `checks/drawings_d05_overlay.png`.

### 4.3 Former land uses, infilled land, railway lines (Arup Drawing 6)

* Source: `PRA_002.pdf` p4. Drawing Title "Potential sources related to former land uses"; "Scale at A3 1:4,250";
  "Drawing 6"; Rev "F1", "2019-08-22"; plot stamp "22/08/2019 16:06:35".
* Legend, verbatim: "Site boundary"; "Historic land use on site*": "1916, Iron foundry", "1939, Tank",
  "1939, Concrete blocks manufactory", "1939, Electricity substation", "1939, Car manufactory",
  "1962, Car manufactory expansion", "1966, Concrete blocks manufactory expansion", "1966, Tank", "1972, Depot",
  "1988, Freight container depot", "1991, Tank", "1991, Texaco warehouse"; "Infilled land" (black cross-hatch);
  "Historic railway lines": "1897", "1916", "1939", "1966"; "Dagenham breach boundary": "1864", "1939", "1962", "1966";
  note "*From historic mapping since 1864."
* Registration: 1:4,250 frame, section 2.1. Pixel size 0.270 m.
* Reading, land use: colour. The map tints have the hue and saturation of their legend patch; a pixel takes a class
  when its hue is within 10 degrees and its saturation (1 - min/max) within 0.035 of the patch.
  Key: `checks/drawings_d06_legend_key.csv`.
* Reading, infilled land: hatch. Dark neutral pixels that form straight runs of at least 9 px at +45 or -45 degrees
  are kept; the space between hatch lines is filled (closing radius 18 px, lines are 27 px apart, then opening
  radius 6 px); a pixel is inside the hatch area where both directions are present.
* Reading, railway lines: colour of the legend line (1916 (255,178,178), 1939 (136,203,102), 1966 (203,102,181));
  a cell is flagged when it holds at least 1 m2 of line pixels.
* Cells, `d6_landuse`: none 5,378; 1962, Car manufactory expansion 644; 1939, Car manufactory 218; 1991, Texaco
  warehouse 203; 1939, Tank | 1939, Concrete blocks manufactory 135; 1988, Freight container depot 120; 1972,
  Depot 54; 1966, Concrete blocks manufactory expansion 49; 1916, Iron foundry 42.
* Cells, `d6_infilled`: 1 = 1,179, 0 = 5,664. `d6_hatch_any`: 1 = 1,391, 0 = 5,452.
* Cells, railway: 1916 = 325, 1939 = 525, 1966 = 56.
* Replicate: the same hatch procedure on Drawing 7 (`PRA_003.pdf` p1, "Numbered sources", 1:3,000, 0.191 m/px)
  agrees in 6,743 of 6,843 cells (Drawing 7 only: 87, Drawing 6 only: 13). On Drawing 7 other symbols lie over part
  of the hatch. The Drawing 7 value is kept in `checks/drawings_work/cells_d06.csv` (`d7_infilled_frac_check`), not
  in the output table.
* Known problems:
  * "1939, Tank" and "1939, Concrete blocks manufactory" have the same legend colour (201,248,179) and cannot be
    separated; the class label joins both.
  * The tanks (1939, 1966, 1991) and the 1939 electricity substation are smaller than a cell and are drawn in a
    more saturated colour than their legend patch. They are in no cell of `d6_landuse`.
  * Besides the large hatched areas the drawing shows rows of crosses along lines. They are read here as the same
    hatch clipped to polygons narrower than the hatch spacing. This reading was not confirmed against the PRA text.
    These cells are 1 in `d6_hatch_any` but 0 in `d6_infilled`. (212 cells have that combination; the number also
    includes cells at the edge of the large hatched areas with 5-50 % hatch.)
  * 1916 line pixels that cross the orange 1962 tint are missed (close hue). The 1897 line is grey and is not
    extracted. Railway flags mark the drawn line, about one cell wide; they are not a corridor width.
  * The years are the map editions on which Arup found the feature ("From historic mapping since 1864"), not
    construction dates.
* Overlays: `checks/drawings_d06_overlay_landuse.png`, `checks/drawings_d06_overlay_infilled.png`,
  `checks/drawings_d06_overlay_railway.png`, `checks/drawings_d07_overlay_infilled.png`.

### 4.4 Age of fill and 2-4 m excavation (Balfour Beatty 1992 plan) - coarse layer

* Source: `PRA_012.pdf` p17 (scan, no text layer; the following was read by eye). Title "AREAS & DEPTHS OF
  EXCAVATION AND AGES OF FILL"; Thames Power Limited, Barking Reach Power Station; drawing no. 16152-10-BB-896,
  revision R03; revision dates 05.2.92, 23.3.92, 30.4.92; "© Balfour Beatty Projects & Engineering Limited 1992";
  original scale 1:1000 (the scan is a reduction: 2480 x 3508 px, 0.24 m per pixel).
* Legend, verbatim (`data_input/drawings_bb17_legend_boxes.csv`): "1st RECLAIMED 1721-1862",
  "1st RECLAIMED 1897-1920", "1st RECLAIMED 1920-1940", "1st RECLAIMED POST 1940"; "EXCAVATION DEPTHS": "2-4m",
  "4-6m", ">6m". The plan also has a shoreline legend (1721; 1862 & 1915; 1940; 1966; 1974; 1983) and
  "SITE BOUNDARY".
* Registration: section 2.2 (affine on 28 grid-line intersections, RMSE 0.61 m; leave-one-line-out 0.79 m).
* Reading: hatch direction. Straight runs of at least 25 px at +45, -45, 0 and 90 degrees are detected and the
  space between parallel lines is filled (closing radius 36 px). Which pattern belongs to which legend text is
  measured in the legend boxes on the scan: "/" only = 1721-1862; "\" only = 1897-1920; both diagonals =
  1920-1940; square grid = POST 1940. Solid black (7 x 7 opening) = "2-4m".
* Cells, `bb_fill_age`: 1st RECLAIMED 1897-1920 2,700; 1920-1940 2,052; 1721-1862 644; POST 1940 103; none 1,344.
  `bb_excav_2_4m`: 1 = 217, 0 = 6,626.
* Why coarse: registration is sub-cell, but the hatch lines are about 40 px (9.6 m) apart for "\" and crossed
  hatch and about 64 px (15 m) for "/". A class boundary that runs across the hatch direction is located only to
  about one line spacing, i.e. 1 to 3 cells.
* Known problems:
  * "none" has three different causes: (a) outside the 1992 site boundary, where the plan has no hatch (the
    south-east of the 2019 site; 745 of the 1,344 "none" cells are in the Arup "Texaco" zone, and the match of
    that zone with the area outside the 1992 boundary was judged by eye); (b) under solid black "2-4m" areas, which hide the hatch
    (199 of the 217 `bb_excav_2_4m` cells are "none"); (c) gaps left by labels and other linework. "none" must
    not be read as "not reclaimed".
  * "4-6m" has an empty outlined box as its legend symbol and ">6m" a symbol that is not legible in the scan.
    Neither is extracted, so `bb_excav_2_4m` = 0 does not mean "no excavation".
  * Weakness of the northing grid lines, section 2.2.
* Overlay: `checks/drawings_bb17_overlay.png`.

### 4.5 Plausibility between layers

`checks/drawings_crosstabs.txt` cross-tabulates the layers with each other and with the Arup zone of the grid.
Examples: 1,048 of the 1,179 `d6_infilled` cells are in the "Breach" zone; all 103 "POST 1940" cells are
`d6_infilled` = 1; all 63 cells of the 14 m excavation class hold a 2019 structure. Of the 217 `bb_excav_2_4m`
cells, 171 are inside an Arup Drawing 4 excavation and 46 are not. The two excavation drawings are 27 years
apart and are not expected to be identical; the differences were not investigated.

## 5. Layers attempted and dropped, or not attempted

| item | status | reason |
|---|---|---|
| Arup Drawing 7 numbered sources (S1-S14) as a per-cell layer | not built | Drawing 7 redraws the polygons of Drawings 5 and 6 and attaches numbers with callout lines; linking number to polygon needs manual matching against the PRA table and adds no new geometry. Only its hatch was used (replicate in 4.3). |
| Drawing 6 "Dagenham breach boundary" 1864, 1939, 1962, 1966 | not built | open dash-dot lines, mostly at the east edge of the site. A layer "inside the breach in year X" needs the lines closed by hand, which would be interpretation. |
| Drawing 6 railway line 1897 | dropped | grey line; cannot be separated by colour from hatch and basemap linework. |
| Drawing 6 tanks and 1939 electricity substation | dropped as cell classes | smaller than a cell and not in the legend colour (4.3). |
| Drawing 5 cooling water pipes and tunnel, fuel distillate pipelines | not extracted | hatch and line symbols; the pipe hatch colour matches the aerial background (4.2). |
| BB plan "4-6m" and ">6m" excavation | dropped | outline-only and illegible legend symbols (4.4). |
| BB plan shorelines by year, site boundary | not attempted | line features on a bilevel scan; no automatic way to tell the lines apart. |
| BB hole-location plan (`PRA_012.pdf` p16) | decoded only | not registered. The fill-age plan has its own printed grid, so p16 was not needed for registration; as a result there is no hole-based check of 2.2. |
| `PRA_012.pdf` pp18-19 | decoded only | not examined. |
| Arup Drawing 3 "Previous ground investigation" | used for the registration check only | hole positions, not a ground-disturbance layer. |
| Arup Drawings 8-10 (proposed investigation and monitoring locations) | no layer | not records of past disturbance; only their site boundary was read (2.1). |

## 6. Judgement calls and parameter choices

These are choices made here, not facts from the drawings. Each is a constant at the top of the script named.

* Cell rule: majority of pixels, with the pixel share kept in a separate column. `d4_excav_depth_m` and
  `bb_fill_age` take the most frequent class, "0" / "none" included. `d5_structure` and `d6_landuse` take the most
  frequent class only if fills cover at least half of the cell. `d6_infilled` and `bb_excav_2_4m` are 1 from a
  share of 0.5.
* Extra columns to keep features narrower than a cell: `d4_excav_depth_max_m` (10 % threshold) and `d6_hatch_any`
  (hatch area at least 5 % of the cell, or at least 12 run pixels of each hatch direction).
* Colour tolerances: Drawing 4 midpoints between legend values; Drawing 5 tolerance 12 per channel; Drawing 6 hue
  10 degrees, saturation 0.035 (0.07 for lines). The hue tolerance was raised from 6 to 10 after the iron foundry
  was under-detected on the overlay.
* Hatch filling radii: 18 px (Drawing 6 and 7), 36 px (BB plan), set from the measured hatch spacing.
* Railway flag threshold: 1 m2 of line pixels per cell.
* Merged classes where the legend colours are identical or closer than the tolerance (4.2, 4.3).
* Drawing 3 check: 7 hole labels sit away from the standard label offset; they are paired by minimum total
  distance, flagged, and left out of the statistics.
* BB plan: affine instead of similarity (2.2); the layer is marked coarse because of the hatch spacing (4.4).

## 7. Checks not done

* No sensitivity test of the tolerances and radii in section 6 (how many cells change if they are varied).
* No independent point check for the 1:4,250 frame and none for the BB plan (2.1, 2.2).
* The CCITT decoder output was not compared with a second decoder.
* The overlays were inspected at reduced size during this work; this was not a systematic audit, and no person
  has reviewed them.
* The hand-typed BB legend text, title block text and grid-line values were read by eye from the scan once.
* The reading of the rows of crosses on Drawing 6 as narrow infilled strips was not confirmed (4.3).
* No comparison with contamination data (left to a later step by instruction).

## 8. Files

| file | content |
|---|---|
| `data/archive_drawings_cells.csv` | output table |
| `data_input/drawings_bb17_gridlines.csv`, `drawings_bb17_legend_boxes.csv` | hand-typed inputs with source page |
| `checks/drawings_registration_arup.json`, `_arup_log.txt`, `_arup_boundary_residuals.csv`, `_arup_d03_holes.csv` | Arup registration and its checks |
| `checks/drawings_site_boundary_bng.csv` | the 42 boundary vertices in BNG |
| `checks/drawings_bb17_registration.json`, `_gridline_fit.csv`, `_control_residuals.csv` | BB registration |
| `checks/drawings_d04_*`, `drawings_d05_*`, `drawings_d06_*`, `drawings_d07_*`, `drawings_bb17_*` | per-drawing legend keys, class counts, logs, overlays |
| `checks/drawings_class_counts.csv` | cells per class, all layers |
| `checks/drawings_crosstabs.txt` | cross-tabulations between layers |
| `checks/drawings_run_log.txt` | sizes and hashes of the outputs of the last run |
| `checks/drawings_work/` | intermediate files (extracted strips, mosaics, decoded scans, vector dumps, per-drawing cell tables); all regenerated by 21–27 |
