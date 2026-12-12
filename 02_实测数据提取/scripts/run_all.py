"""Run the whole 02_实测数据提取 workflow in order and write a manifest.

Usage:
    <python with pypdf> scripts/run_all.py

The scripts use only the standard library and pypdf. The manifest records the
interpreter, pypdf version, input PDFs, output sizes and SHA-256 hashes so a
third party can check that a re-run produced the same files.
"""
import hashlib
import os
import platform
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = [
    "01_parse_phase1.py",
    "02_checksum_phase1.py",
    "03_phase1_second_route.py",
    "04_parse_phase2.py",
    "05_phase2_holes_coverage.py",
    "06_crosscheck_phase1_main_text.py",
    "07_c4sl_values.py",
    "08_compare_standards.py",
    "09_spot_checks.py",
]

try:
    import pypdf
except ImportError:
    sys.exit("pypdf is required. Run this with the Python that has pypdf installed.")

log_path = os.path.join(ROOT, "checks", "run_all.log")
os.makedirs(os.path.dirname(log_path), exist_ok=True)
start = time.strftime("%Y-%m-%d %H:%M:%S")
lines = [f"start {start}", f"python {sys.version.split()[0]} ({sys.executable})",
         f"pypdf {pypdf.__version__}", f"platform {platform.platform()}", ""]

for name in SCRIPTS:
    script = os.path.join(HERE, name)
    print(f"=== {name} ===", flush=True)
    t0 = time.time()
    p = subprocess.run([sys.executable, "-I", script], cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       encoding="utf-8", errors="replace")
    dt = time.time() - t0
    lines.append(f"--- {name} (exit {p.returncode}, {dt:.1f}s) ---")
    lines.append(p.stdout.rstrip())
    lines.append("")
    print(p.stdout, end="")
    if p.returncode != 0:
        lines.append(f"STOPPED at {name}")
        break

lines.append(f"end {time.strftime('%Y-%m-%d %H:%M:%S')}")
with open(log_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

# manifest of outputs; logs and the manifest itself are excluded so that a
# re-run on the same interpreter produces the same manifest.
manifest = []
for folder in ("data", "checks"):
    d = os.path.join(ROOT, folder)
    for fn in sorted(os.listdir(d)):
        p = os.path.join(d, fn)
        if not os.path.isfile(p) or fn.endswith(".log") or fn == "run_manifest.txt":
            continue
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        manifest.append((folder, fn, os.path.getsize(p), h.hexdigest()))

with open(os.path.join(ROOT, "checks", "run_manifest.txt"), "w", encoding="utf-8") as f:
    f.write(f"python {sys.version.split()[0]}\npypdf {pypdf.__version__}\n")
    f.write(f"platform {platform.platform()}\n\n")
    f.write("folder\tfile\tbytes\tsha256\n")
    for row in manifest:
        f.write("\t".join(map(str, row)) + "\n")

print(f"\nlog: {log_path}")
print(f"manifest: {os.path.join(ROOT, 'checks', 'run_manifest.txt')}")
