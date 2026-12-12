"""SHA-256 values of the reproducible files of folders 02-11.
Run:  D:\\anaconda3\\python.exe -X utf8 -I 12_复跑与校验\\checksums.py           compare the files with SHA256SUMS.txt
      D:\\anaconda3\\python.exe -X utf8 -I 12_复跑与校验\\checksums.py --write   rebuild SHA256SUMS.txt from the current files
Covered: README and other notes at folder level, scripts/*.py, tables in data/ and data_input/, tables and logs directly in
checks/, the lab programs, page and check result. Not covered: figures, model parameters (data/models, *.npz), intermediate
work folders, lab/runs, and the logs listed in VARIABLE, which record run times."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
LIST = os.path.join(HERE, "SHA256SUMS.txt")
FOLDERS = ["02_实测数据提取", "03_孔位定位核实", "04_BGS钻孔核对", "05_分区统计与空间检验", "06_网格与起始状态",
           "07_场地污染全貌", "08_修复推演", "09_数据清洗与图层", "10_训练与对比", "11_实验室"]
TABLE_EXT = {".csv", ".txt", ".json", ".md", ".log"}
VARIABLE = {
    "02_实测数据提取/checks/run_all.log",
    "11_实验室/lab/checks/main_settings_check.txt",
}


def wanted(rel):
    parts = rel.split("/")
    ext = os.path.splitext(rel)[1].lower()
    if "__pycache__" in parts or rel in VARIABLE:
        return False
    rest = parts[1:]
    if len(rest) == 1:
        return ext == ".md"
    sub = rest[0]
    if sub == "scripts":
        return ext == ".py"
    if sub in ("data", "data_input"):
        return ext in TABLE_EXT
    if sub == "checks":
        return len(rest) == 2 and ext in TABLE_EXT
    if sub == "lab":
        if rest[1] == "runs":
            return False
        return ext in {".py", ".html", ".js", ".css", ".txt"}
    return False


def files():
    out = []
    for top in FOLDERS:
        for dp, dn, fn in os.walk(os.path.join(BASE, top)):
            for f in fn:
                rel = os.path.relpath(os.path.join(dp, f), BASE).replace("\\", "/")
                if wanted(rel):
                    out.append(rel)
    return sorted(out)


def sha(rel):
    return hashlib.sha256(open(os.path.join(BASE, rel), "rb").read()).hexdigest()


if "--write" in sys.argv:
    rows = ["%s  %s" % (sha(r), r) for r in files()]
    open(LIST, "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
    print("written:", len(rows), "files")
else:
    listed = {}
    for line in open(LIST, encoding="utf-8"):
        if line.strip():
            h, r = line.rstrip("\n").split("  ", 1)
            listed[r] = h
    bad = [r for r, h in listed.items() if not os.path.exists(os.path.join(BASE, r)) or sha(r) != h]
    new = [r for r in files() if r not in listed]
    print("listed: %d  match: %d  differ or missing: %d  not listed: %d" % (len(listed), len(listed) - len(bad), len(bad), len(new)))
    for r in bad:
        print("  differ or missing:", r)
    for r in new:
        print("  not listed:", r)
