"""Run the scripts of this folder in order.
Default: 01-09, then the figure scripts fig01_03, fig04, fig05, fig06_07 and fig08, then the figure scripts again with the
argument zh for the Chinese figures. Reads the layer tables already in data/, the Figure 2 picture written by 41 and the
2022 log transcription in data_input/.
--from-sources: first rebuild the layer tables from the drawings and public datasets (22-28, 31-36).
21 and 41 (page extraction) and logs_2022/ need pypdf and are run separately; see archive_drawings_notes.md section 1 and the head of 41.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = ["01_inventory.py", "02_black_ash_points.py", "03_clean.py", "04_clean_2022.py", "05_within_hole_variance.py", "06_encode.py", "07_layers.py", "08_associations.py",
        "09_before_after.py", "fig01_03.py", "fig04.py", "fig05.py", "fig06_07.py", "fig08.py",
        "fig01_03.py zh", "fig04.py zh", "fig05.py zh", "fig06_07.py zh", "fig08.py zh", "fig08.py bare"]
SOURCES = ["22_stitch_and_preview.py", "23_register_arup.py", "24_d04_excavation_depth.py", "25_d06_former_land_use.py",
           "26_d05_current_structures.py", "27_bb17_fill_age.py", "28_assemble_drawings.py",
           "31_landfill.py", "32_lidar.py", "33_landline.py", "34_historic_maps_inventory.py", "35_bgs_points.py",
           "36_assemble_public.py"]

todo = (SOURCES if "--from-sources" in sys.argv else []) + MAIN
for name in todo:
    print("==", name, flush=True)
    script, *args = name.split()
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(HERE, script)] + args, capture_output=True, text=True, encoding="utf-8")
    tail = [l for l in r.stdout.splitlines() if l.strip()][-1:] if r.stdout else []
    print("  ", *tail, flush=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        sys.exit(1)
print("all scripts finished:", len(todo))
