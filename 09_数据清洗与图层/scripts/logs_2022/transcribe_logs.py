# Transcription of Delta-Simons 19-1616.02 logs BH054-BH070A (report pages 83-104).
# Values typed from the rendered pages; this script only checks and writes them out.
import csv, os, re, sys

OUT = sys.argv[1]
A = "Phase2_GCRA_p0001-0100.pdf"
B = "Phase2_GCRA_p0101-0200.pdf"
MGP = "MADE GROUND: "
DS, TP = "Dynamic sampler", "Trial pit"

# hole: (type, final depth, elevation, E, N, file, page, date, note)
# layers: (base, reduced level printed at base, stratum, description)
H = {}
def hole(hid, typ, final, elev, e, n, f, p, note, layers):
    H[hid] = dict(typ=typ, final=final, elev=elev, e=e, n=n, f=f, p=p, note=note, layers=layers)

C1 = "Concrete recovered as light grey sandy GRAVEL. Gravel is angular fine to coarse concrete. Sand is fine to coarse."

hole("BH054", DS, "3.00", "1.90", "549021.01", "182745.30", A, 83,
     "Date 01/02/2022. Remarks: completed at 3.0 mbgl due to being 1 m into natural strata; groundwater not encountered.", [
    ("0.90", "1.00", "MG", MGP + C1 + " Frequent rebar 30x30mm thick."),
    ("1.70", "0.20", "MG", MGP + "Brown gravelly fine to coarse SAND. Gravel is angular fine to coarse concrete and brick. | Side note printed: Refusal at 1.5m. Subsequently broken out with JCB and proceeded further."),
    ("2.80", "-0.90", "ALV", "Soft to firm bluish grey CLAY. (ALLUVIUM)"),
    ("3.00", "-1.10", "PEAT", "Spongy brown fibrous PEAT. Organic odour. (PEAT)"),
])
hole("BH055", DS, "3.00", "1.92", "549021.11", "182728.29", A, 84,
     "Date 01/02/2022. Remarks: completed at 3.0 mbgl due to being 1 m into natural strata; groundwater not encountered.", [
    ("0.50", "1.42", "MG", MGP + C1),
    ("0.80", "1.12", "MG", MGP + "Light brown slightly gravelly fine to coarse SAND. Gravel is angular fine to coarse concrete and brick."),
    ("1.30", "0.62", "MG", MGP + "Dark brown slightly sandy GRAVEL. Gravel is angular fine to coarse concrete and brick. Sand is fine to coarse."),
    ("3.00", "-1.08", "ALV", "Soft bluish grey CLAY. (ALLUVIUM)"),
])
hole("BH056", TP, "1.50", "1.84", "549017.43", "182700.57", A, 85,
     "Date 26/01/2022. Remarks: excavation terminated at 1.5 mbgl due rebar and concrete restrictions; groundwater not encountered. Base of made ground not reached.", [
    ("0.50", "1.34", "MG", MGP + "Concrete recovered as light grey slightly sandy GRAVEL. Gravel is angular to subangular fine to coarse concrete with frequent rebar (30x30mm) and occasional fibres (suspected asbestos). Sand is fine to coarse."),
    ("0.90", "0.94", "MG", MGP + "Brown sandy GRAVEL. Gravel is angular to subrounded fine to coarse flint. Sand is fine to coarse."),
    ("1.10", "0.74", "MG", MGP + "Very soft orangish brown mottled black slightly gravelly CLAY. Gravel is angular to subrounded fine to coarse flint."),
    ("1.50", "0.34", "MG", MGP + "Very soft black mottled bluish grey gravelly CLAY. Gravel is angular to subrounded fine to coarse flint. Occasional fibres (suspected asbestos). One glass bottle (100mm x30mm)."),
])
hole("BH057", DS, "5.00", "1.97", "549090.27", "182627.74", A, 86,
     "Date 02/02/2022. Water strike 2.50 m. 'Borehole complete at 5.00 m bgl' and remarks say 5.0 mbgl; the Borehole Diameter box on the same page prints Depth Base 3.00.", [
    ("1.00", "0.97", "MG", MGP + "Concrete recovered as light grey gravelly fine to coarse SAND. Gravel is angular fine to coarse concrete."),
    ("3.30", "-1.33", "MG", MGP + "Black gravelly fine to coarse SAND. Gravel is angular fine to coarse concrete and brick."),
    ("5.00", "-3.03", "PEAT", "Plastic brown fibrous PEAT. Organic odour. (PEAT)"),
])
hole("BH058", DS, "3.00", "1.93", "549070.57", "182536.76", A, 87,
     "Date 01/02/2022. Remarks: completed at 3.0 mbgl due to being 1 m into natural strata; groundwater not encountered.", [
    ("0.50", "1.43", "MG", MGP + "Dark brown very gravelly fine to coarse SAND. Gravel is angular fine to coarse concrete and brick. Rare plastic fragments."),
    ("1.00", "0.93", "MG", MGP + "Brown sandy slightly clayey GRAVEL. Gravel is angular fine to coarse concrete and brick. Sand is fine to coarse."),
    ("1.70", "0.23", "MG", MGP + "Black slightly sandy GRAVEL. Gravel is angular to subangular fine to coarse brick and flint. Sand is fine to coarse."),
    ("2.80", "-0.87", "ALV", "Firm bluish grey CLAY. (ALLUVIUM)"),
    ("3.00", "-1.07", "PEAT", "Spongy brown fibrous PEAT. (PEAT)"),
])
hole("BH059", DS, "5.00", "1.98", "549084.11", "182503.54", A, 88,
     "Date 01/02/2022. Water strike 2.35 m. Hole ended at 5.00 m still in made ground.", [
    ("0.90", "1.08", "MG", MGP + "Concrete recovered as light grey sandy GRAVEL. Gravel is angular to subangular fine to coarse concrete. Sand is fine to coarse."),
    ("1.80", "0.18", "MG", MGP + "Brown gravelly fine to coarse SAND. Gravel is angular to subangular fine to coarse concrete, brick and flint."),
    ("5.00", "-3.02", "MG", MGP + "Brown slightly sandy slightly clayey GRAVEL. Gravel is angular fine to coarse flint. Sand is fine to coarse."),
])
hole("BH060", DS, "1.00", "1.95", "549092.77", "182420.52", A, 89,
     "Date 25/01/2022. Page titled Dynamic Sampler Log; plant printed as 13T JCB (Pammenter). Remarks: completed at 1.0 mbgl due to exceeding time constraints and steel plate; steel plate encountered at 1.0 mbgl. Base of made ground not reached.", [
    ("1.00", "0.95", "MG", MGP + C1 + " | Side note printed: Thick rebar."),
])
hole("BH060A", DS, "0.20", "2.08", "549093.93", "182414.99", A, 90,
     "Date 25/01/2022. Page titled Dynamic Sampler Log; plant printed as 13T JCB (Pammenter). Remarks: completed at 0.2 mbgl due to exceeding time constraints and encountering concrete wall in ground. Base of made ground not reached.", [
    ("0.20", "1.88", "MG", MGP + C1),
])
hole("BH060B", DS, "0.20", "2.07", "549094.00", "182417.00", A, 91,
     "Date 25/01/2022. Page titled Dynamic Sampler Log; plant printed as 13T JCB (Pammenter). Remarks: completed at 0.2 mbgl due to exceeding time constraints. Base of made ground not reached.", [
    ("0.20", "1.87", "MG", MGP + C1),
])
hole("BH060C", DS, "0.20", "2.07", "549094.00", "182414.00", A, 92,
     "Date 25/01/2022. Page titled Dynamic Sampler Log; plant printed as 13T JCB (Pammenter). Remarks: completed at 0.2 mbgl due to exceeding time constraints. Base of made ground not reached.", [
    ("0.20", "1.87", "MG", MGP + C1),
])
hole("BH061", DS, "3.00", "1.98", "549049.81", "182420.27", A, 93,
     "Date 02/02/2022. Remarks: completed at 3.0 mbgl due being 1 m into natural strata; groundwater not encountered. Reduced level at 3.00 m is printed -1.01 (elevation 1.98 minus 3.00 gives -1.02).", [
    ("0.90", "1.08", "MG", MGP + "Concrete recovered as light grey sandy GRAVEL. Gravel is angular fine to coarse concrete, brick and flint. Sand is fine to coarse."),
    ("1.20", "0.78", "MG", MGP + "Dark grey sandy GRAVEL. Gravel is angular fine to coarse concrete, brick and flint. Sand is fine to coarse."),
    ("1.30", "0.68", "MG", MGP + "Black sandy GRAVEL. Gravel is angular fine to coarse brick and flint. Sand is fine to coarse."),
    ("2.90", "-0.92", "ALV", "Firm bluish grey CLAY. (ALLUVIUM)"),
    ("3.00", "-1.01", "PEAT", "Spongy brown fibrous PEAT. (PEAT)"),
])
hole("BH062", DS, "3.00", "1.94", "549075.22", "182370.00", A, 94,
     "Date 01/02/2022. Remarks: completed at 3.0 mbgl due to being 1 m into natural strata; groundwater not encountered.", [
    ("0.70", "1.24", "MG", MGP + C1),
    ("1.20", "0.74", "MG", MGP + "Brown sandy GRAVEL. Gravel is angular to subangular fine to coarse concrete and brick. Sand is fine to coarse."),
    ("1.60", "0.34", "MG", MGP + "Black slightly gravelly fine to coarse SAND. Gravel is angular fine to coarse brick and flint."),
    ("3.00", "-1.06", "ALV", "Soft to firm bluish grey CLAY. (ALLUVIUM)"),
])
hole("BH063", DS, "4.00", "1.95", "549073.62", "182345.10", A, 95,
     "Date 01/02/2022. Remarks: completed at 4.0 mbgl due to being 1 m into natural strata; groundwater not encountered. Layer 2 is printed as MADE GROUND with the side note 'Reworked natural material'.", [
    ("1.30", "0.65", "MG", MGP + "Brown sandy GRAVEL. Gravel is angular to subangular fine to coarse concrete, brick and flint. Sand is fine to coarse."),
    ("2.70", "-0.75", "MG", MGP + "Firm bluish grey CLAY. | Side note printed: Reworked natural material."),
    ("2.80", "-0.85", "MG", MGP + "Soft black slightly gravelly CLAY. Gravel is angular fine to coarse brick."),
    ("3.80", "-1.85", "ALV", "Firm bluish grey CLAY. (ALLUVIUM)"),
    ("4.00", "-2.05", "PEAT", "Plastic brown fibrous PEAT. (PEAT)"),
])
hole("BH064", DS, "4.00", "1.89", "549068.77", "182301.68", A, 96,
     "Date 31/01/2022. Water strike 1.55 m. Remarks: completed at 4.0 mbgl due to being 1 m into natural strata.", [
    ("0.50", "1.39", "MG", MGP + "Brown slightly sandy GRAVEL. Gravel is angular to subangular fine to coarse concrete and brick. Sand is fine to coarse."),
    ("1.20", "0.69", "MG", MGP + "Soft brown very gravelly CLAY. Gravel is angular to subangular fine to coarse concrete and brick."),
    ("2.00", "-0.11", "MG", MGP + "Dark brown sandy GRAVEL. Gravel is angular fine to coarse concrete, brick and ceramic tiling."),
    ("2.50", "-0.61", "MG", MGP + "Brown angular to subrounded fine to coarse GRAVEL."),
    ("3.50", "-1.61", "ALV", "Firm bluish grey CLAY. (ALLUVIUM)"),
    ("4.00", "-2.11", "PEAT", "Firm brown fibrous PEAT. (PEAT)"),
])
hole("BH065", DS, "5.00", "1.47", "548964.38", "182199.74", A, 97,
     "Date 24/01/2022. Water strike 4.00 m, rising to 2.3 m after 20 minutes.", [
    ("0.50", "0.97", "MG", MGP + "Concrete recovered as light grey slightly sandy GRAVEL. Gravel is angular to subangular fine to coarse concrete, with frequent rebar (10x10mm). Sand is fine to coarse."),
    ("0.60", "0.87", "MG", MGP + "Brown very sandy GRAVEL. Gravel is angular to subrounded fine to coarse brick and occasional flint. Sand is fine to coarse."),
    ("1.20", "0.27", "MG", MGP + "Black slightly sandy very gravelly CLAY. Gravel is angular to subangular fine to coarse concrete, flint, brick and glassy slag. Sand is fine to coarse. Rare angular to subangular metal fragments (50x50mm)."),
    ("2.40", "-0.93", "ALV", "Firm brownish grey CLAY. Frequent organic fibres. (ALLUVIUM)"),
    ("5.00", "-3.53", "PEAT", "Brown fibrous PEAT. (PEAT)"),
])
hole("BH066", DS, "5.00", "1.92", "549052.76", "182239.73", A, 98,
     "Date 24/01/2022. Water strike 4.00 m, rising to 2.6 m after 20 minutes.", [
    ("0.50", "1.42", "MG", MGP + "Concrete recovered as light brown very sandy GRAVEL. Gravel is angular to subrounded fine to coarse concrete, brick and flint. Sand is fine to coarse."),
    ("0.70", "1.22", "MG", MGP + "Brown very sandy GRAVEL. Gravel is angular to subrounded fine to coarse brick with occasional flint. Sand is fine to coarse."),
    ("1.20", "0.72", "MG", MGP + "Dark brown gravelly fine to coarse SAND. Gravel is angular to subrounded fine to coarse flint, brick and glassy slag. Rare plastic pipes (200x70mm)."),
    ("2.00", "-0.08", "MG", MGP + "Black very sandy GRAVEL with low cobble content. Gravel is angular to subangular fine to coarse flint and concrete. Sand is fine to coarse. Cobbles are subangular to angular brick (150mm x 70mm). Organic odour."),
    ("3.00", "-1.08", "ALV", "Firm brownish grey CLAY with frequent organic fibres. (ALLUVIUM)"),
    ("5.00", "-3.08", "PEAT", "Spongy brown fibrous PEAT. Organic odour. (PEAT)"),
])
hole("BH067", TP, "2.70", "1.94", "549075.38", "182240.45", A, 99,
     "Date 27/01/2022. Remarks: completed at 2.7 mbgl due to being 1 m into natural strata; groundwater not encountered.", [
    ("0.60", "1.34", "MG", MGP + "Concrete recovered as light grey slightly sandy GRAVEL. Gravel is angular to subangular fine to coarse concrete with frequent rebar (10x10 to 20x20mm). Sand is fine to coarse."),
    ("1.10", "0.84", "MG", MGP + "Brown sandy GRAVEL. Gravel is angular to subangular fine to coarse flint, brick and concrete. Sand is fine to coarse."),
    ("1.60", "0.34", "MG", MGP + "Firm black slightly gravelly CLAY. Gravel is subangular to subrounded fine to coarse flint, brick and concrete. Hydrogen sulphide odour."),
    ("2.70", "-0.76", "ALV", "Soft to firm bluish grey mottled yellowish brown slightly gravelly CLAY. Gravel is subangular to subrounded fine to coarse flint. (ALLUVIUM)"),
])
L68 = [
    ("0.30", "2.15", "MG", MGP + "Brown slightly sandy GRAVEL. Gravel is angular to subangular fine to coarse flint and brick. Sand is fine to coarse. Occasional plastic fragments."),
    ("0.70", "1.75", "MG", MGP + "Black gravelly fine to coarse SAND. Gravel is angular to subangular fine to coarse flint and brick. Occasional plastic fragments."),
    ("2.00", "0.45", "MG", MGP + "Dark brown sandy slightly clayey GRAVEL with low cobble content. Gravel is angular to subangular fine to coarse flint, brick and concrete. Sand is fine to coarse. Cobbles are subangular to subrounded fine brick. Occasional plastic fragments."),
]
hole("BH068", DS, "5.00", "2.45", "549212.94", "182292.14", A, 100,
     "Date 27/01/2022 - 31/01/2022. Plant printed as Premier Compact 100. Water strike 2.20 m. Same coordinates and elevation as BH068A; remarks: excavated by excavator to 2.4 mbgl, then dynamic sampler to 5 mbgl. All seven layers are printed as MADE GROUND, including layer 6 'Spongy brown fibrous PEAT' (2.80-4.00 m, no core recovery 3-4 m) and layer 7 silt; hole ended at 5.00 m with no natural stratum named.", L68 + [
    ("2.60", "-0.15", "MG", MGP + "Black slightly sandy GRAVEL with low cobble content. Gravel is angular to subangular fine to coarse flint and brick. Occasional metal nails, cobbles of flint and brick and plastic fragments. Rare organic material, wood. Occasional pockets of soft to firm orange mottled white slightly sandy gravelly clay with suspected asbestos fibres bound within clay matrix. One pocket of (200mmx200mm) white silt. Strong organic and sulphur odour."),
    ("2.80", "-0.35", "MG", MGP + "Dark grey slightly clayey SILT. Occasional black mottling."),
    ("4.00", "-1.55", "MG", MGP + "Spongy brown fibrous PEAT. Organic odour. | Side note printed: No core recovery between 3-4m due to compressed peat during the drilling process."),
    ("5.00", "-2.55", "MG", MGP + "Grey and white slightly clayey SILT. Organic odour."),
])
hole("BH068A", TP, "2.40", "2.45", "549212.94", "182292.14", B, 1,
     "Date 27/01/2022 - 31/01/2022. Water strike 2.20 m. Trial pit at the BH068 position (same coordinates and elevation); layers 1-3 repeat BH068, layer 4 stops at 2.40 m where BH068 prints 2.60 m. Base of made ground not reached.", L68 + [
    ("2.40", "0.05", "MG", MGP + "Black slightly sandy GRAVEL with low cobble content. Gravel is angular to subangular fine to coarse flint and brick. Occasional metal nails, cobbles of flint and brick and plastic fragments. Occasional pockets of soft to firm orange mottled white slightly sandy gravelly clay. One pocket of (200mmx200m) white silt. Strong organic and sulphur odour."),
])
hole("BH069", TP, "2.80", "2.49", "549207.41", "182246.01", B, 2,
     "Date 27/01/2022. Water strike 2.00 m. Remarks: completed at 2.4 mbgl due to significant wall collapse (the strata column and 'Trial pit complete' line print 2.80 m). Base of made ground not reached.", [
    ("0.40", "2.09", "MG", MGP + "Brown slightly sandy GRAVEL. Gravel is angular to subrounded fine to coarse flint and brick. Sand is fine to coarse. Occasional plastic fragments."),
    ("1.40", "1.09", "MG", MGP + "Blackish brown gravelly fine to coarse SAND. Gravel is angular to subrounded fine to coarse flint and brick. Occasional plastic fragments, glass, metal nails and cobbled brick. Pockets of soft blue mottled cream silty clay (300mmx300mm)."),
    ("1.80", "0.69", "MG", MGP + "Black slightly clayey gravelly fine to coarse SAND. Gravel is angular to subangular fine to coarse brick and concrete. Occasional brick. Occasional suspected asbestos fibres bound in clay matrix. Occasional blue staining."),
    ("2.00", "0.49", "MG", MGP + "Grey sandy slightly clayey GRAVEL. Gravel is subangular to subrounded fine to coarse brick and concrete. Sand is fine to coarse. Frequent ceramic pipe."),
    ("2.80", "-0.31", "MG", MGP + "Brown mottled grey SILT. Occasional organic material including wood (500x30mm), organic fibres and ceramic fragments. Occasional suspected asbestos fibres bound in silt. | Side note printed: Black staining 2 to 2.8m."),
])
L70 = [
    ("0.30", "2.16", "MG", MGP + "Light brown sandy GRAVEL. Gravel is angular to subrounded fine to coarse flint and brick. Sand is fine to coarse. Frequent plastic fragments."),
    ("1.20", "1.26", "MG", MGP + "Black sandy GRAVEL. Gravel is angular to subangular fine to coarse flint and brick. Sand is fine to coarse. Frequent plastic fragments."),
]
D70 = "Black slightly sandy GRAVEL. Gravel is angular fine to coarse flint, concrete and brick. Frequent plastic, wood and glass. Hydrogen sulphur odour. Two pipes encountered at 1.5m (decommissioned water and electrical (100x100mm)). One glass bottle. Rare pockets of soft cream gravelly clay (100x100mm). Occasional blue staining from 1.4 to 2.8m."
hole("BH070", DS, "5.00", "2.46", "549202.13", "182200.54", B, 3,
     "Date 27/01/2022 - 31/01/2022. Water strike 1.90 m. Side note printed: 'Excavated as trial pit 0 to 2.6m'. Same coordinates and elevation as BH070A; remarks give the excavator depth as 2.4 mbgl, then dynamic sampler to 5 mbgl. Hole ended at 5.00 m still in made ground.", L70 + [
    ("3.00", "-0.54", "MG", MGP + D70),
    ("5.00", "-2.54", "MG", MGP + "Soft black slightly gravelly CLAY. Gravel is subangular fine to coarse brick and flint. Hydrogen sulphide odour."),
])
hole("BH070A", TP, "2.60", "2.46", "549202.13", "182200.54", B, 4,
     "Date 27/01/2022. Water strike 1.90 m. Trial pit at the BH070 position (same coordinates and elevation); remarks: completed at 2.6 mbgl, pit direction altered due to a concrete slab. Base of made ground not reached.", L70 + [
    ("2.60", "-0.14", "MG", MGP + D70),
])

kw = re.compile(r"\b(ash|ashy|clinker|slag)\b", re.I)
strata_rows, hole_rows, problems = [], [], []
for hid, h in H.items():
    top = "0.00"; issues = []
    for i, (base, rl, st, desc) in enumerate(h["layers"], 1):
        if float(base) <= float(top): issues.append(f"layer {i} base not below top")
        d = float(h["elev"]) - float(base) - float(rl)
        if abs(d) > 0.0051: issues.append(f"layer {i}: elevation - base differs from printed reduced level {rl} by {d:+.2f} m")
        printed = desc.startswith(MGP) if st == "MG" else ("(ALLUVIUM)" in desc if st == "ALV" else "(PEAT)" in desc)
        assert printed, (hid, i)
        strata_rows.append([hid, i, top, base, st, desc + " [stratum as printed]",
                            "yes" if kw.search(desc) else "no", h["f"], h["p"]])
        top = base
    if top != h["final"]: issues.append(f"last layer base {top} != final depth {h['final']}")
    problems += [(hid, x) for x in issues]
    chk = "Depth check: layers contiguous from 0.00, last base = final depth."
    hole_rows.append([hid, h["typ"], h["final"], h["elev"], h["e"], h["n"], 1, h["f"], h["p"], h["note"] + " " + chk])

def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

write("phase2_log_strata.csv",
      ["hole_id", "layer_no", "top_m", "base_m", "stratum", "description_printed", "ash_or_clinker_mentioned", "source_file", "source_page"], strata_rows)
write("phase2_log_holes.csv",
      ["hole_id", "hole_type", "final_depth_m", "ground_level_mOD", "easting", "northing", "n_pages", "source_file", "source_pages", "note"], hole_rows)

print("holes", len(hole_rows), "layers", len(strata_rows))
print("problems:", problems)
for hid, h in H.items():
    mg = [b for b, _, s, _ in h["layers"] if s == "MG"]
    allmg = all(s == "MG" for _, _, s, _ in h["layers"])
    # MG rows are always the top run in these logs
    assert [s for _, _, s, _ in h["layers"]][:len(mg)] == ["MG"] * len(mg)
    print(f"{hid}: " + (f"not proven, >= {h['final']} m" if allmg else f"{mg[-1]} m"))
print("slag/ash rows:", [(r[0], r[1]) for r in strata_rows if r[6] == "yes"])
