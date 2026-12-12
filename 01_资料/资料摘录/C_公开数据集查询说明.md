# Open public datasets check: former Barking Reach Power Station, Chequers Lane, Dagenham RM9 6PF

Date of all queries: 2026-12-02. Site centre BNG E 549090, N 182120. "Site bbox" below means the rough box given in the brief: E 548850–549350, N 181850–182800 (WGS84 approx. 0.143825–0.151428 E, 51.515968–51.524372 N). The true site boundary was not available, so "inside" means inside this box, not inside the red line.

Saved results folder (all files below are in it):
`D:\Claude_jiajia\07_毕业设计\02_论文写作\论文-NCA\10_261116_CDRF2027投稿准备\01_资料/公开数据\`

Scripts (not in the results folder):
`C:\Users\jiang\AppData\Local\Temp\claude\a41677efd8ba557c\9ccd6050-0341-4b14-a65d-091e8f3aba0a\scratchpad\scripts\`
(`osgb.py`, `bgs_bh_table.py`, `bgs_scan_sizes.py`, `poly_summary.py`, `arcgis_query.py`, `nls_sheets.py`, `wq_points.py`, `tiff_info.py`)

Coordinate note: BNG to WGS84 conversion used a 7-parameter Helmert transform (about 3–5 m accuracy), only to build query boxes. Filtering "inside site bbox" used the BNG easting/northing attributes returned by each service.

---

## 1. BGS borehole records

**What exists**
- BGS Single Onshore Borehole Index (SOBI), served by the BGS OGC API Features collection `onshoreboreholeindex`. Fields: reference (e.g. TQ48SE494), name, grid_ref, easting, northing, precision, length (depth, m), year_known, scan_url, ags_log_url, water_well_ref.
- Query used (site bbox + 500 m): `https://ogcapi.bgs.ac.uk/collections/onshoreboreholeindex/items?f=json&bbox=0.136415,51.511607,0.158843,51.528732&limit=2000`
- Result: 268 records in the 500 m buffer box; **67 records inside the site bbox**. All 268 carry a `scan_url` and scan category `*_Y`; none has an `ags_log_url`.
- The 67 on-site records by group:
  - 41 × "POWER STATION" series (TQ48SE494–538): boreholes PB1–PB5, EB1–EB27 (19.5–45.5 m), trial pits TP EP1–EP14 and TP EC34–EC47 (0–4 m). Precision ±1 m. `year_known` is empty for all 41 (date not found in the index).
  - 14 × Channel Tunnel Rail Link 1989 (TQ48SE1076–1086, 1330–1334), 16.8–50 m.
  - 5 × Chequers Lane 1989 (TQ48SE670–674): BHE1, BHE3, TPEP1–3.
  - 4 × Pike Lane Site – Dagenham Dock trial pits 1980 (TQ48SE1401–1404), 3.2–3.5 m, precision ±10 m.
  - 3 × deep water wells 1931–1936 (TQ48SE471, 476, 477), 122–138 m.
- Scan access: each `scan_url` (pattern `https://api.bgs.ac.uk/sobi-scans/v1/borehole/scans/items/<bgs_id>`) returns a PDF directly, no login. HEAD check of the 67 on-site scans: 66 returned HTTP 200, total 59.5 MB, largest 7.9 MB; TQ48SE494 errored on HEAD but downloaded normally by GET (429,676 bytes).
- BGS AGS borehole index (`agsboreholeindex`, digital AGS data): **0 records** in the 500 m buffer box.
- BGS GeoIndex "Site investigation reports" layer: indexed by 5 km square only (E 545000–550000, N 180000–185000), 55 report titles for that square, including "BARKING POWER STATION" (ACCNO 15646), "BARKING POWER STATION, BARKING EAST SITE" (15646), "BARKING POWER SATION BARKING CEGB SITE PHASE 3" (17205), "CHOATS ROAD DAGENHAM DOCKS ESSEX" (17565), "FORDS DAGENHAM" (17541). Whether these refer to this site or to the older Barking (Creekmouth) station cannot be told from the index. Reports themselves are not online in this layer.

**Licence**: Index: Open Government Licence (BGS dataset page: "Free for commercial, research and public use under the Open Government Licence"). Scans: BGS "Scanned records" page states scans are free to view, print or download under OGL with the acknowledgement "Contains British Geological Survey materials © UKRI [year]". Note: the data.gov.uk record for the scans shows licence "Not set".

**URLs**
- https://ogcapi.bgs.ac.uk/collections/onshoreboreholeindex
- https://www.bgs.ac.uk/datasets/boreholes-index/
- https://www.bgs.ac.uk/information-hub/scanned-records/
- GeoIndex viewer: http://mapapps2.bgs.ac.uk/geoindex/home.html?layer=BGSBoreholes
- SI reports index layer: https://map.bgs.ac.uk/arcgis/rest/services/GeoIndex_Onshore/boreholes/MapServer/3

**Retrieved (files)**
- `bgs_onshoreboreholeindex_bbox500m.geojson` (raw API result, 268 features)
- `bgs_onshoreboreholeindex_bbox500m.csv` (flattened, with `in_site_bbox` flag; the 67 on-site records sort first)
- `bgs_onsite_scan_sizes.csv` (HTTP status and byte size of each on-site scan)
- `bgs_agsboreholeindex_bbox500m.geojson` (empty result)
- `bgs_geoindex_site_investigation_reports_bbox500m.json`
- `bgs_scan_samples/BGS_891053_TQ48SE494_PowerStation_PB1.pdf`, `bgs_scan_samples/BGS_891077_TQ48SE518_PowerStation_TP_EP1.pdf` (two sample scans only)

**Not done / failed**
- The other 65 on-site scans were not downloaded (59.5 MB in total; URLs are in the CSV).
- Scan contents were not read: the PDFs are encrypted (owner-permission), and no PDF renderer was available in this environment. So whether the logs record made ground thickness or chemical tests is **not verified**.

---

## 2. Environment Agency LIDAR (Defra Data Services Platform)

**What exists** (tile search for the site bbox; all products fall in one 5 km tile, id `TQ4580`, label `TQ48se`)
- LIDAR Composite DTM 2022: 1 m, 2 m
- LIDAR Composite First Return DSM 2022: 1 m, 2 m; Last Return DSM 2022: 1 m, 2 m
- Time-stamped LIDAR Tiles DTM and DSM: 2003 (0.5 m, 1 m), 2007 (0.5 m), 2012 (0.5 m), 2018 (1 m), 2022 (0.5 m)
- National LIDAR Programme DTM / DSM / First Return DSM / Intensity / VOM / Point Cloud: 2018, 2020 (1 m)
- LIDAR Point Cloud: 2012, 2014, 2018, 2022
- Vertical aerial photography tiles: RGB 2008 (0.4 m), RGBN 2009 (0.2 m), night time 2012 (0.2 m)

**Download route**
- Interactive: https://environment.data.gov.uk/survey (draw polygon, pick product/year/resolution, download 5 km tile ZIP).
- The page's own search call: `POST https://environment.data.gov.uk/tiles/collections/survey/search` with a GeoJSON Polygon body (`Content-Type: application/geo+json`). Returned 37 product/year/resolution entries.
- Direct tile URL pattern: `https://environment.data.gov.uk/tiles/collections/survey/<product>/<year>/<resolution>/TQ4580`, e.g. `.../lidar_composite_dtm/2022/1/TQ4580` (returns `lidar_composite_dtm-2022-1-TQ48se.zip`), `.../lidar_tiles_dtm/2003/1/TQ4580`.
- Site-sized clip without the whole tile: WCS `https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m/wcs`, coverage `13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m`, `subset=E(548850,549350)&subset=N(181850,182800)&format=image/tiff`. This worked.

**Licence**: Open Government Licence (data.gov.uk record for LIDAR Composite 2022 1 m). Stated vertical accuracy ±15 cm RMSE per contributing survey; composite built from surveys 6 June 2000 to 2 April 2022.

**Retrieved (files)**
- `defra_survey_tile_search_site_bbox.json` (37 entries with tile URLs)
- `ea_lidar_composite_dtm_1m_site_bbox_wcs.tif` (4.06 MB GeoTIFF, 500 × 950 px, float32, EPSG:27700, exactly the site bbox; values min −9.71, median 1.96, max 22.64 m; all 475,000 cells valid). The −9.71 m minimum has not been located or explained.

**Not done / failed**
- No 5 km tile ZIP was downloaded. File sizes are **not shown**: the tile endpoint rejects HEAD (405) and GET responses carry no Content-Length.
- `https://environment.data.gov.uk/api/tiles/...` returned 403 "Cross-site request refused"; not pursued.
- Which survey date fed the 2022 composite at this site was not checked (survey index: https://environment.data.gov.uk/spatialdata/survey-index-files/ogc/features/v1).
- WCS availability for the time-stamped tiles (2003–2022) was not tested; those are only confirmed as 5 km tile downloads.

---

## 3. EA Historic Landfill Sites and Permitted Waste Sites

**Historic Landfill Sites** (polygon layer; query envelope = site bbox + 1 km) — 6 polygons returned. One overlaps the site bbox:

| hld_ref | Site name | Licence holder | Waste flags | First / last input | Licence issued / surrendered | Position |
|---|---|---|---|---|---|---|
| **EAHLD11427** | **Dagenham Dock** (site_ref DL329, 8BD008; wrc_ref 5060/0008) | ARC Aggregates | industrial = Yes, special = Yes | 1939-12-31 / 1990-10-31 | 1990-10-09 / 1991-07-11 | Polygon E 549099–549310, N 181519–182503, area 95,887 m². 12 of 16 vertices lie inside the site bbox (eastern strip). Site centre is 128 m west of the polygon edge. |
| EAHLD11425 | Dagenham Slag Bank (Ford Slag Bank) | Ford Motor Company Limited | inert, industrial | – / 1984-09-25 | 1981 / 1981 | E 549474–549842, N 182134–182240; about 125 m east of the bbox edge |
| EAHLD11213 | Ex-City of London Site | Ford Motor Company Limited | inert, commercial, household | – / 1988-12-31 | 1982 / 1991 | 0.6 km east |
| EAHLD32398 | Renwick Road LFS | – | commercial | 1952 / – | – | 0.9 km west |
| EAHLD11046 | Renwick Road Landfill Site | LB Barking and Dagenham | inert, industrial, commercial, household, special | 1977 / 1993 | 1977 / 1993 | 1.1 km west |
| EAHLD11278 | Riverside Golf Course (Thamesmead) | Casemore Engineering Limited | inert | 1992 / 1993 | 1992 / 1993 | south of the Thames |

No record is named "Dagenham Breach"; EAHLD11427 "Dagenham Dock" is the polygon on the site's eastern side. Gas control and leachate control fields are empty for it.

**Permitted Waste Sites – Authorised Landfill Site Boundaries**: **0 polygons** within the same 1 km envelope.

**EA Public Register, waste operations** (point search, 1 km radius): 13 permits. Nearest: BB3005TG Hanson Quarry Products Europe Ltd, "Dagenham Dock Aggregate Recycling Facility, Land on Breach Lane", E 549231 N 182155 (145 m from centre, A15 materials recycling facility). Others at 188–265 m are waste treatment/skip operators on Perry Road and Chequers Lane.

**Licence**: Environment Agency **Conditional Licence** (not OGL) for all three, per data.gov.uk metadata: one-year duration, personal-data condition. https://www.gov.uk/government/publications/environment-agency-conditional-licence/environment-agency-conditional-licence

**URLs**
- Historic landfill FeatureServer: https://environment.data.gov.uk/arcgis/rest/services/EA/HistoricLandfill/FeatureServer/0
- Historic landfill OGC API / WFS: https://environment.data.gov.uk/spatialdata/historic-landfill/ogc/features/v1 , https://environment.data.gov.uk/spatialdata/historic-landfill/wfs
- Authorised landfill FeatureServer: https://environment.data.gov.uk/arcgis/rest/services/EA/PermittedWasteSitesAuthorisedLandfillSiteBoundaries/FeatureServer/0
- Public register API: https://environment.data.gov.uk/public-register/waste-operations/registration.json?easting=549090&northing=182120&dist=1
- National EPR Waste Sites ZIP (not downloaded): https://environment.data.gov.uk/api/file/download?fileDataSetId=f3edf4f4-30b4-4e36-afc5-418d27d901f4&fileName=Environmental%20Permitting%20Regulations%20-%20Waste%20Sites.zip

**Retrieved (files)**: `ea_historic_landfill_bbox1km.geojson` (6 polygons, EPSG:27700), `ea_authorised_landfill_boundaries_bbox1km.geojson` (empty), `ea_public_register_waste_operations_1km.json` (13 items).

---

## 4. BGS geology (625k / 50k, artificial ground) and soil geochemistry

**BGS Geology 625k** (OGL, vector via OGC API): there is no artificial-ground theme at this scale. At the site: superficial = Alluvium (clay, silt and sand) and River Terrace Deposits; bedrock = Thanet Sand Formation and Lambeth Group.
- https://ogcapi.bgs.ac.uk/collections/bgsgeology625ksuperficial , https://ogcapi.bgs.ac.uk/collections/bgsgeology625kbedrock
- Files: `bgs_bgsgeology625ksuperficial_site_bbox.geojson`, `bgs_bgsgeology625kbedrock_site_bbox.geojson`

**BGS Geology 50k** (WMS, includes an Artificial ground layer): WMS capabilities state delivery under OGL with BGS acknowledgement. GetFeatureInfo at 10 points:
- Made Ground (MGR-ARTDP, "Made Ground – Artificial deposit", source map ew257 Romford, NOM_BGS_YR 1996) mapped at (549090,182120), (549100,182600), (549100,181900), (549200,182400), (549250,182000).
- No artificial ground mapped at (548900,182200), (548950,182300), (549300,182200), (549000,182750).
- Superficial everywhere sampled: Alluvium – Silt. Bedrock: Thanet Formation; Lambeth Group at the northern point.
- This layer gives extent only, no thickness. The 50k vector data product itself is a licensed BGS product; only the WMS view/query route was confirmed as open.
- WMS: https://map.bgs.ac.uk/arcgis/services/BGS_Detailed_Geology/MapServer/WMSServer (layers `BGS.50k.Artificial.ground`, `BGS.50k.Superficial.deposits`, `BGS.50k.Bedrock`)
- File: `bgs_50k_wms_getfeatureinfo_site_points.xml` (7 points; the first response for 548900,182200 in this file is empty, a repeat query returned Alluvium + Thanet Formation with no artificial ground; the three extra points were checked on screen only).

**London Earth / G-BASE urban topsoil chemistry**
- Point data are **not open**: BGS lists London Earth as a Premium dataset, "available to licence", price "available on request". About 6,600 topsoil samples collected 2005–2009, 50+ inorganic determinands.
- Open parts: (a) sample location index in GeoIndex (location, sample number, analyte list; no concentrations); (b) interpolated view-only rasters for Pb, Fe, Ca, Cu, Ni (ArcGIS MapServer, capability "Map" only); (c) PDF maps for As, Cd, Ca, Cr, Cu, Fe, Pb, Ni, Se, Zn.
- Sample index near the site: 14 G-BASE topsoil samples in the bbox + 1 km envelope. **One lies inside the site bbox**: sample "4 64 1346", E 548944 N 182558 (topsoil "A" and deeper profile "S" samples). Next nearest: E 548206 N 182525 (about 0.9 km west) and E 548035 N 182234.
- UK Compiled Topsoil Dataset, 500 m GeoTIFF grids for 41 elements: OGL, about 2.4 MB per element ZIP. Whether Greater London is covered was not verified; at 500 m the site is one or two cells.
- URLs: https://www.bgs.ac.uk/datasets/london-earth/ ; https://map.bgs.ac.uk/arcgis/rest/services/GeoIndex_Onshore/geochemistry/MapServer/0 ; https://map.bgs.ac.uk/arcgis/rest/services/LondonEarth/LondonEarth/MapServer ; https://www.bgs.ac.uk/datasets/uk-topsoil-geochemistry/ ; https://resources.bgs.ac.uk/topsoil-datasets/topsoil-geoTIFFs/UK_topsoil_data_geotiff_Pb_v1.zip
- Files: `bgs_geoindex_topsoil_samples_bbox1km.json`, `bgs_geoindex_profilesoil_samples_bbox1km.json`, `bgs_geoindex_urban_geochem_reports_bbox1km.json` (empty).
- Not downloaded: topsoil GeoTIFF grids, London Earth PDFs. `https://www.bgs.ac.uk/datasets/g-base-for-london/` returned 404.

---

## 5. OS open products and historic OS maps (National Library of Scotland)

**OS OpenData** (OGL; OS Data Hub downloads API, no key needed)
- OS OpenMap – Local, version 2026-10, 100 km square TQ: Shapefile 220.4 MB, GML 223.4 MB, GeoTIFF 1,129 MB. `https://api.os.uk/downloads/v1/products/OpenMapLocal/downloads?area=TQ`
- OS Open Zoomstack, version 2026-12, GB only: GeoPackage 4,317 MB, MBTiles 2,860 MB. `https://api.os.uk/downloads/v1/products/OpenZoomstack/downloads`
- Not downloaded. Files: `os_openmaplocal_TQ_downloads.json`, `os_openzoomstack_downloads.json` (download listings only).

**NLS historic maps** — sheet footprints intersecting the site bbox, from the public catalogue WFS that the NLS "Find by place" viewer uses (`https://geoserver4.nls.uk/geoserver/wfs`). Survey/revision dates as catalogued:

| Series | Scale | Survey / revision dates available online | Sheets |
|---|---|---|---|
| OS 25 inch | 1:2,500 | revised 1895 (publ. 1897); revised 1915 (publ. 1916, 1919); revised 1939–1940 (publ. 1946–1947). First edition 1862–66 is listed "No copy in NLS" | Essex LXXIV.14, LXXIV.15, LXXXII.2, LXXXII.3; Essex (New Series) LXXXVII.5, LXXXVII.9; Kent II.4 |
| OS six inch | 1:10,560 | surveyed 1862–66 (publ. 1870–75); revised 1893–95 (publ. 1898–99); revised 1907 (Kent sheet, publ. 1910); revised 1915 (publ. 1921, c.1933); revised 1938 (publ. c.1946) | Essex LXXIV, LXXXII, nLXXXVII (NW, SW); Kent II |
| OS National Grid | 1:1,250 | surveyed 1961 (publ. 1962); revised 1965, 1971, 1973 (publ. 1966, 1972, 1974) | TQ4881NE, TQ4882NE, TQ4882SE, TQ4981NW, TQ4982NW, TQ4982SW |
| OS National Grid | 1:2,500 | revised 1961 (publ. 1963); revised 1957–62 (publ. 1966) | TQ4882–TQ4982, TQ4881–TQ4981 |
| OS National Grid | 1:10,560 / 1:10,000 | publ. 1950 (pre-1930 to 1949), 1969 (1955–68), 1975 (1955–74). 1984 and 1996 editions listed as in copyright, no image | TQ48SE |
| OS 1:25,000 | 1:25,000 | publ. 1947, 1948, 1951, 1953, 1959, 1965, 1971. 1979, 1988, 1992 editions in copyright, no image | 51/48, TQ48, TQ48/58 |
| OS air photo mosaics | 1:1,250 | photography April 1947 | 51/4881 NE, 51/4882 NE, 51/4982 NW |
| Geological Survey | 1:10,560 and 1:63,360 | six-inch London nVI.SE & nVII.SW, surveyed 1914–20, publ. 1936; one-inch Sheet 257 Romford (Drift), publ. 1925, reprint 1951 | – |
| Land Utilisation Survey | 1:25,000 | surveyed 1960–68, publ. 1970 | Sheet 225 |
| OS one inch | 1:63,360 | 49 sheets, 1801 to 1940 | – |

Gap for dating fill phases: nothing at large scale on NLS after the 1973 revision. The period to the last landfill input (1990) and the power station build is not covered by NLS images; the next open elevation/imagery evidence is EA LIDAR 2003 and EA aerial photography 2008–2009.

**Licence**: NLS states the licence per image in the viewer; most OS sheets are CC-BY (NLS) with credit "Reproduced with the permission of the National Library of Scotland". Land Utilisation Survey is CC-BY-NC-SA. The licence of each individual sheet above was not checked. Terms for bulk use of georeferenced tile layers were not found on the copyright page.
- https://maps.nls.uk/geo/find/ , https://maps.nls.uk/geo/explore/ , https://maps.nls.uk/copyright.html
- Each sheet's view URL (e.g. https://maps.nls.uk/view/144899023 for TQ4982NW 1962) is in the CSV.

**Retrieved (files)**: `nls_map_sheets_site_bbox.csv`, `nls_map_sheets_site_bbox.json` (catalogue records only; no map images downloaded).

---

## 6. Open groundwater data within about 500 m

**BGS water wells (GeoIndex index, OGL)** — 14 in the bbox + 500 m envelope; 2 inside the site bbox:
- TQ48/61 (TQ48SE471) Chequers Lane Dagenham Dock, E 548880 N 182210, 137.2 m, 1931, Chalk Group; water level readings: 3 (1959–1969).
- TQ48/63F (TQ48SE477) Ford Motor Dagenham Fords 6, E 549340 N 182600, 138.4 m, 1936, Chalk Group; water level readings: 3 (1939–1969); chemistry flag "Yes".
- Within 500–900 m: Fords 8 (1937), Fords 2 (1930; 35 level readings 1939–1980), Fords 3 (1931), Thunderer Road Barking (2023, 96 m), five Hindmans Way wells (2005, 20–22 m, Alluvium and River Terrace Deposits), Dagenham Dock (1915).
- The index gives counts and flags only; the readings and chemistry values are not in the layer. No shallow (made ground / alluvium) monitoring well is indexed inside the site bbox.
- BGS aquifer properties: 0 records. BGS borehole geochemistry: 0 records.
- BGS Hydrogeology 625k, two polygons intersect the site bbox: Lambeth Group (class 1C, low productivity aquifer) and Thanet Sand Formation (class 1B, moderately productive aquifer).
- URLs: https://map.bgs.ac.uk/arcgis/rest/services/GeoIndex_Onshore/boreholes/MapServer/2 (water wells), `/8` (well water levels), `/9` (aquifer properties); https://map.bgs.ac.uk/arcgis/rest/services/GeoIndex_Onshore/hydrogeology/MapServer/0

**EA Water Quality Archive (new API; the old `/water-quality/id/...` API now returns 404)**
- `GET https://environment.data.gov.uk/water-quality/sampling-point?easting=549090&northing=182120&radius=1` with header `Accept: application/geo+json`. Spec: https://environment.data.gov.uk/water-quality/openapi.json
- 4 sampling points within 1 km, 16 within 2 km. **No groundwater sampling point within 2 km.**
  - TH-AB383800 "BARKING POWER STATION: DAGENHAM", E 549000 N 182300, closed, type "TRADE - RELEASE TO AIR": 14 observations, operator self-monitoring of air emissions (e.g. CO2 in kilotonnes, 2002). Not groundwater.
  - TH-PTNE0139 "AMEY ROADSTONE M/W: DAGENHAM", E 549100 N 181500, open, mineral workings trade discharge: 47 observations from 2000.
  - Others are Thames estuary, Gores Brook, Beam River and Crossness STW points.
- Licence: page footer states OGL v3.0 "except where otherwise stated"; no API-specific licence statement found.

**EA Hydrology API, groundwater level stations**: none within 500 m. Nearest are Crossness Chalk and Crossness Sand (E 548249 N 180601, 1.7 km, south of the Thames, opened 1986 and 1988); next Beckton (4.1 km, Chalk). `https://environment.data.gov.uk/hydrology/id/stations.json?observedProperty=groundwaterLevel&lat=51.51833&long=0.147396&dist=2`

**Retrieved (files)**: `bgs_geoindex_water_wells_bbox500m.json`, `bgs_geoindex_well_water_levels_bbox500m.json`, `bgs_geoindex_aquifer_properties_bbox500m.json`, `bgs_geoindex_borehole_geochemistry_bbox500m.json`, `bgs_geoindex_hydrogeology_625k_site_bbox.json`, `ea_water_quality_sampling_points_1km.geojson`, `ea_water_quality_sampling_points_2km.geojson`, `ea_water_quality_TH-AB383800_observations.csv`, `ea_water_quality_TH-PTNE0139_observations.csv`, `ea_hydrology_groundwater_level_stations_2km.json`, `ea_hydrology_groundwater_level_stations_5km.json`.

**Not checked**: EA aquifer designation and Source Protection Zone layers; EA groundwater quality data outside the Water Quality Archive.

---

## 7. Status of the City of London wholesale markets relocation and the site's future

- **26 November 2024**: the Court of Common Council ratified the decision to end the plan to co-locate Smithfield and Billingsgate at Dagenham Dock, citing risen project costs. Traders to stay at current sites until at least 2028, with financial support to relocate. The City said it would work with Barking and Dagenham Council "to unlock the Dagenham Dock site". Source (City of London press release, 26 Nov 2024): https://news.cityoflondon.gov.uk/city-of-london-corporation-ends-markets-move-to-dagenham-as-traders-decide-their-next-move/
- East London Advertiser (page shows no date; refers to the 26 November meeting) reports the City had "already spent £308 million purchasing and remediating the site in Dagenham". https://www.eastlondonadvertiser.co.uk/news/24756871.dagenham-regeneration-plan-billingsgate-smithfield-move-axe/
- **7 November 2025**, North East Londoner: the 42-acre plot is empty and still owned or controlled by the City; the council says it is in a Strategic Industrial Location and will go to employment uses; the council is working with Thames Freeport on a wider masterplan; how and when it will be marketed was not defined. https://www.nelondoner.co.uk/news/barking-dagenham/07112025-broken-promises-at-dagenham-dock-how-a-1-billion-plan-slipped-away
- **3 December 2025**: Albert Island (Royal Docks, Newham, 25 acres, GLA land) announced as the new preferred site for Smithfield and Billingsgate, so the markets are not returning to Dagenham. From search results only, pages not opened: https://www.constructionenquirer.com/2025/12/03/iconic-london-meat-and-fish-markets-line-up-royal-docks-move/ ; https://www.london.gov.uk/md3470-albert-island-food-markets-budget
- **5 November 2026** (latest item found): City of London press release, the Corporation "seeks long-term partner" for "the former Barking Power Station site in Dagenham Dock", 42 acres, process run by CBRE. Options named: data centre, industrial and logistics, cold store and open storage; meanwhile lettings to local industrial operators under way. https://news.cityoflondon.gov.uk/city-of-london-corporation-seeks-long-term-partner-to-unlock-one-of-east-londons-most-significant-regeneration-opportunities/
- Land listing posted 5 November 2026 (CBRE, vendor City of London Corporation): freehold, price on application, within SIL; uses acceptable in principle: warehousing/cold storage, data centres, logistics and storage, open storage; "ability to secure 100MVA by mid 2030s"; site described as vacant, levelled, partly tarmacked or hardcored with some concrete areas and a spoil heap; **initial offers due 27 January 2027**. https://www.landsale.co.uk/properties/162903
- No decision on a buyer, partner or end use was found as of 2 December 2026. No planning application for a new use was searched for on the LBBD planning register.

---

## What failed or was blocked (all items)

- BGS scan PDFs: content unreadable here (encrypted PDFs, no renderer); only availability and size confirmed.
- Defra survey tiles: file sizes not exposed; `/api/tiles/` route returned 403; no bot check or login was bypassed.
- EA old Water Quality Archive API: retired (404); replaced by the new API used above.
- BGS page `datasets/g-base-for-london/`: 404.
- NLS: per-sheet licence and tile-layer terms not confirmed.
- No CAPTCHA or login was encountered on any service used.
