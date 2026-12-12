# 12 复跑与校验

本文件夹供第三方核对，内容包括：复跑全部脚本的命令、文中主要数字的出处、结果文件的 SHA-256 校验值。

| 文件 | 内容 |
|---|---|
| `复跑命令.md` | 文件夹 02–11 的复跑命令与预期输出，按运行顺序排列 |
| `关键数字.md` | 主要数字及其所在的结果文件 |
| `SHA256SUMS.txt` | 文件夹 02–11 中说明文件、脚本、数据表与核对结果的校验值 |
| `checksums.py` | 核对或重新生成校验值 |

## 核对校验值

在 `10_261116_CDRF2027投稿准备` 下运行：

```powershell
D:\anaconda3\python.exe -X utf8 -I 12_复跑与校验\checksums.py
```

输出相符的文件数，并列出不相符、缺少和未登记的文件。加参数 `--write` 时，按当前文件重新生成 `SHA256SUMS.txt`。

校验值包括各文件夹的说明文件、`scripts/` 中的脚本、`data/` 与 `data_input/` 中的表、`checks/` 中的表和日志（不含子文件夹），以及实验室的程序、页面和核对结果。不包括图片（PNG、PDF 写有生成时间）、模型参数（`data/models/`、`*.npz`）、中间文件（`03_孔位定位核实/work/`、`09_数据清洗与图层/checks/drawings_work/` 等）、实验室的运行记录（`11_实验室/lab/runs/`），以及记录了运行时间的两个日志：`02_实测数据提取/checks/run_all.log`、`11_实验室/lab/checks/main_settings_check.txt`。

## 各部分对应的文件

| 内容 | 文件 |
|---|---|
| 实测土样、C4SL 对照、超标数 | `02_实测数据提取/README.md`、`checks/exceedance_summary.csv`、`checks/digest_spotcheck.md` |
| 勘探孔坐标、高程与分区复核 | `03_孔位定位核实/README.md`、`data/holes_master.csv`、`checks/dtm_and_zone_summary.txt` |
| BGS 钻孔对照、LIDAR 负地形 | `04_BGS钻孔核对/README.md`、`checks/bgs_summary.txt`、`checks/lidar_summary.txt` |
| 分区统计、空间检验、污染程度分级 | `05_分区统计与空间检验/README.md`、`checks/spatial_test.csv`、`checks/level_lines.csv` |
| 5 米网格与起始状态 | `06_网格与起始状态/README.md`、`data/year0_cells.csv`、`checks/year0_summary.txt` |
| 逐项指标的发现与修复方法的适用范围 | `07_场地污染全貌/README.md`、`checks/indicator_summary.csv`、`data/ea_matrix_options.csv` |
| 修复推演的参数与结果 | `08_修复推演/README.md`、`参数表.md`、`checks/run_summary.csv` |
| 清洗、深度分层、编码、33 个图层、图层与指标的关系（图 1–8） | `09_数据清洗与图层/README.md`、`data/cleaning_decisions.csv`、`data/cells_by_horizon.csv`、`data/layer_catalogue.csv`、`checks/08_associations.csv` |
| 各预测模型的 5 折交叉验证、深度分层评估、全场预测图、折外标定修复决策（图 9–17） | `10_训练与对比/README.md`、`checks/04_scores_summary.csv`、`checks/04_horizon_scores_summary.csv`、`checks/09_decision.csv` |
| 实验室与文件夹 10、09 的一致性 | `11_实验室/README.md`、`lab/checks/main_settings_check.txt` |
