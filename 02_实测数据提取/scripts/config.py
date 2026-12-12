"""Single config block for all scripts in this folder.

All paths are derived from the location of this file, so the folder can be
re-run in place. Override by editing the constants below.
Run every script with:  python.exe -I <script>   (pypdf is the only third-party dependency)
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent          # ...\02_实测数据提取\scripts
OUT = HERE.parent                               # ...\02_实测数据提取
BASE = OUT.parent                               # ...\10_261116_CDRF2027投稿准备

SRC_9A = BASE / "01_资料/规划申请/21-00903-AOD_规划条件9a附件"
SRC_LIT = BASE / "01_资料/文献"
SRC_DIGEST = BASE / "01_资料/资料摘录" / "A_Arup两份报告正文摘录.md"

# Phase 1 (Arup 2021)
P1_PDF = SRC_9A / "GCRA_InitialRemediationStrategy_Seg005.pdf"
P1_PAGES = (28, 63)                             # 1-based PDF pages of Appendix F1 screening table
P1_MAIN = SRC_9A / "GCRA_InitialRemediationStrategy_Seg001.pdf"

# Phase 2 (2022)
P2_HWOL = [SRC_9A / "Phase2_GCRA_p0950-1000.pdf",
           SRC_9A / "Phase2_GCRA_p1001-1050.pdf",
           SRC_9A / "Phase2_GCRA_p1051-1118.pdf"]
P2_MAIN = SRC_9A / "Phase2_GCRA_p0001-0100.pdf"
P2_COORD_PAGES = (62, 64)                       # Delta-Simons Table 1

# C4SL
C4SL_MAIN = SRC_LIT / "CLAIRE2014_SP1010_C4SL_Main_Report.pdf"
C4SL_POLICY = SRC_LIT / "DEFRA2014_SP1010_C4SL_Policy_Companion_Document.pdf"
C4SL_ERRATUM = SRC_LIT / "CLAIRE2014_SP1010_C4SL_Project_Erratum_Dec2014.pdf"

DATA = OUT / "data"
CHECKS = OUT / "checks"
DATA.mkdir(exist_ok=True)
CHECKS.mkdir(exist_ok=True)
