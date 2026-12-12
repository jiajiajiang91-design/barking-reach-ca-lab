# 02 实测数据提取与标准对照

## 内容

本文件夹将 Arup 公开报告中 2020 年场地勘察（2021 年报告）与 2022 年补充勘察（2022 年报告）的土样化验结果由 PDF 表格提取为可复核的 CSV，并在**样品与独立勘探孔层面**与两套标准比较：

1. Arup 表中列出的商业用地通用评估标准（generic assessment criteria, GAC）：CLEA 1.07，1% 土壤有机质（soil organic matter, SOM）；`Seg001 p.38`、`Phase2 p.21`。
2. 英国 Defra/CL:AIRE 2014 年最终 C4SL（6% SOM；`Policy Companion p.13`）中的商业用地（Commercial）、公共开放空间 1（POSresi）和公共开放空间 2（POSpark），共 6 种物质 × 3 种用地 = **18 个**数值，全部参与比较。

统计仅在样品与勘探孔层面进行，不做插值，不映射到 5 m 网格，也不判定用地。

## 输入（均位于 `01_资料/规划申请/21-00903-AOD_规划条件9a附件/` 与 `01_资料/文献/`）

| 文件 | 用途 |
|---|---|
| `GCRA_InitialRemediationStrategy_Seg005.pdf` p28–63 | 2020 年勘察 Appendix F1 土样筛查表（304 样、257 项） |
| `GCRA_InitialRemediationStrategy_Seg001.pdf` | 2020 年勘察报告正文（表 11–16 与正文摘录核验） |
| `Phase2_GCRA_p0950-1000.pdf`、`p1001-1050.pdf`、`p1051-1118.pdf` | 2022 年补充勘察 HazWasteOnline 报告（53 样） |
| `Phase2_GCRA_p0001-0100.pdf` | 2022 年补充勘察报告正文（Table 1 坐标、Table 7 汇总与正文摘录核验） |
| `01_资料/文献/DEFRA2014_SP1010_C4SL_Policy_Companion_Document.pdf` | 最终 C4SL 数值（p13） |
| `01_资料/文献/CLAIRE2014_SP1010_C4SL_Project_Erratum_Dec2014.pdf` | 2014 年 12 月勘误 |
| `01_资料/文献/CLAIRE2014_SP1010_C4SL_Main_Report.pdf` | C4SL 方法；POSresi / POSpark 定义在 p.71–77 |

## 运行

需使用安装了 `pypdf` 的 Python 3.10+（本机为 `pythoncore-3.14`）：

```powershell
C:\Users\jiang\AppData\Local\Python\pythoncore-3.14-64\python.exe -X utf8 -I scripts\run_all.py
```

`run_all.py` 依次运行 `01`→`09` 号脚本，生成 `checks/run_all.log` 和 `checks/run_manifest.txt`（记录全部输出文件的字节数与 SHA-256）。

## 输出

`data/`
- `phase1_samples.csv`（304 样）、`phase1_determinands.csv`（257 行）、`phase1_soil_long.csv`（29,162 行）、`phase1_cells_raw.csv`。
- `phase2_samples.csv`（53 样）、`phase2_soil_long.csv`（2,159 行）、`phase2_holes.csv`（22 个勘探孔的坐标）。
- `c4sl_values.csv`、`c4sl_conditions.csv`。
- `c4sl_sample_level.csv`（2,451 行，含 2022 年补充勘察的六价铬 13 样与 4 套标准的标志）。
- `exceedance_holes.csv`（116 行，超过任一标准的逐样记录及超标标准清单）。

`checks/`
- `phase1_checksum.csv` / `phase1_checksum_summary.txt`、`phase1_second_route.csv` / `phase1_second_route_summary.txt`：两条独立读取路径的相互校核。
- `phase1_crosscheck_main_text.csv`、`phase2_coverage.csv`、`phase2_crosscheck.txt`。
- `exceedance_summary.csv`（75 行，含样品数与按勘探孔去重后的数目、`>=` 与 `>` 两列）。
- `tph_summary.csv`（含 `CALC_TPH_EC5_EC44`、`A085`、各馏分与 BTEX）、`tph_top10.csv`、`asbestos_summary.csv`、`standards_check_log.txt`。
- `digest_spotcheck.md`、`spot_checks.csv`、`spot_checks_summary.txt`：`09_spot_checks.py` 直接读取原始 PDF 文本层，不调用解析脚本；核对 `01_资料/资料摘录/A_Arup两份报告正文摘录.md` 中的 28 项数字和 12 句引语、10 条 C4SL 引文、10 个 2020 年勘察极值，60/60 一致。
- `run_manifest.txt`。

## 关键结果（样品与独立勘探孔层面）

**2020 年勘察 Made Ground 超标汇总（格式：`样品数 [独立孔数]`，括号外按 `≥` 计数，`>` 与 `≥` 结果不同处单独注明）**

| 物质 | 测试 | 检出 | Arup 商业 GAC | C4SL 商业 | C4SL POS1（POSresi） | C4SL POS2（POSpark） |
|---|---:|---:|---:|---:|---:|---:|
| 砷 | 166 | 166 | 12 [10 个勘探孔] | 12 [10 个勘探孔] | 33 [22 个勘探孔] | 25 [17 个勘探孔]（`>` 为 24） |
| 铅 | 166 | 166 | 17 [14 个勘探孔]（`>` 为 16） | 17 [14 个勘探孔]（`>` 为 16） | 43 [32 个勘探孔] | 28 [21 个勘探孔] |
| 苯并(a)芘 | 167 | 123 | 3 [3 个勘探孔] | 1 [1 个勘探孔] | 10 [9 个勘探孔]（`>` 为 9 [8 个勘探孔]） | 5 [5 个勘探孔] |
| 镉 | 166 | 102 | 0 | 0 | 0 | 0 |
| 六价铬 | 166 | 1 | 0 | 0 | 0 | 0 |
| 苯 | 167 | 0 | 0 | 0 | 0 | 0 |
| 总氰化物 | 166 | 65 | 11 [9 个勘探孔] | 无 C4SL | 无 C4SL | 无 C4SL |

- **2022 年补充勘察（53 样，六价铬 13 样，无地层记录）**：砷 `≥POS1` 8 样、`≥POS2` 4 样；铅 `≥POS1` 3 样、`≥POS2` 1 样；苯并(a)芘 `≥POS1` 1 样；总氰化物 `≥GAC` 2 样；镉、六价铬、苯的超标样品数均为 0。
- **总石油烃（total petroleum hydrocarbons, TPH）与 BTEX**：
  - 2020 年勘察各 TPH-CWG 馏分（有 GAC 者）均低于商业 GAC（超标数为 0）；BTEX 检出极低（苯 0/303、甲苯 2/303 最高 0.021、乙苯 3/303 最高 0.74、二甲苯 6/303 最高 0.72/0.43 mg/kg）。
  - **2020 年勘察总 TPH 取 `CALC_TPH_EC5_EC44 = A073 + A084`**：147/303 检出，中位数 340、p90 1,980、p95 2,900、**最高 `6,300 mg/kg`（`TP055 2.9 m`）**。
  - **源表 `A085` 行（表中所列最高值 `18,315 mg/kg`）不作为总 TPH 使用**：该行将单馏分、`EC5–EC35` 小计与 `EC5–EC44` 小计全部相加，约为总量的 3 倍（168/169 个检出样品核验一致）。在另测单方法总量 `A062`（TPH C10–C40）的 9 个样品中，`A073 + A084` 与 `A062` 接近（如 `BH048 4.6 m` 4,500 对 4,400、`BH052 7.2 m` 2,800 对 2,900；数值见 `data/phase1_soil_long.csv`）。
  - 2022 年补充勘察总 TPH（单一总量项）：29/53 检出，最高 `850 mg/kg`（`BH070A 2.5 m`）。
- **石棉（2020 年勘察，164 个筛查样品均属 Made Ground）**：`A005` 检出 `72/164`（43.9%）；`A006/A007` 定量检出 `32/72`（40 样 `<0.001%`），其中 **`>0.001%` 为 29 样**（`>=0.001%` 为 32 样）、**`>0.01%` 为 13 样**、**`>0.1%` 为 9 样**，最高 `1.53%`（`TP052 2.8 m`）。

## 局限与口径说明

1. **SOM 口径差异**：英国最终 C4SL 基于 **6% SOM** 沙壤土（`Policy Companion p.13` 注 9），而 Arup 商业 GAC 按场地均值采用 **1% SOM**（`Seg001 p.38`、`Phase2 p.21`）。对有机物（苯并(a)芘、苯），6% SOM 的 C4SL 较 1% SOM 的等效标准宽松，论文讨论中须写明。
2. **`>` 与 `>=` 临界值**：Arup 正文表 12 对铅 `2,300` 采用 `>=`（含 `TP053 2.8 m = 2,300`）。本文件夹的汇总同时给出 `n_ge` 和 `n_gt` 两列。
3. **探槽分样编号**：`TP059–TP065` 在 Arup 图上为探槽（Trial Trench），`TP062(1)`、`TP062(2)` 等为同一探槽内的不同采样点，样品表按独立样品列计数。
4. **2022 年补充勘察无地层记录**：HazWasteOnline 文本块不含地层列，仅能按全部 53 样统计。
5. **源表内部的不一致**：A001 石含量在 `BH053 11.5 m` 为 `25%`，而表中所列最大值为 `<0.1%`；石棉测试数在正文表 16 为 183、附录表为 164；`A085` 存在重复相加。以上均按源表原样记录。
