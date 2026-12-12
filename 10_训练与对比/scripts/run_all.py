"""Runs every script of folder 10 in order. Folder 09 must have been run first."""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for name in ("01_dataset.py", "02_checks.py", "03_cross_validation.py", "04_scores.py", "05_importance.py", "06_final_maps.py",
             "07_sensitivity.py", "08_no_neighbour.py", "09_decision.py", "10_fewer_locations_and_targets.py",
             "fig09.py", "fig09.py zh", "fig09.py bare", "fig10.py", "fig10.py zh", "fig11.py", "fig11.py zh",
             "fig12.py", "fig12.py zh", "fig12.py bare", "fig13.py", "fig13.py zh", "fig14.py", "fig14.py zh",
             "fig15.py", "fig15.py zh", "fig15.py bare", "fig16.py", "fig16.py zh", "fig16.py bare",
             "fig17.py", "fig17.py zh", "fig17.py bare"):
    t = time.time()
    print("=====", name, flush=True)
    script, *args = name.split()
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, script)] + args, check=True)
    print("      %.0f s" % (time.time() - t), flush=True)
