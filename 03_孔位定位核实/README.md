# 03 孔位定位核实（2020 年勘察）

## 结论

2020 年场地勘察（Arup 2021 年报告）的 122 个勘探孔编号与 2022 年补充勘察的 22 个勘探孔均具有英国国家格网（British National Grid, BNG）坐标，合并为 144 行的 `holes_master.csv`（`E 548939.3–549244.4, N 182027.9–182757.4`）。

- **119 个常规矢量符号**取自 `01_资料/规划申请/21-00903-AOD_规划条件9a附件/255788_AdditionalGI_Buildings.pdf` p6 Drawing 1；以同一文件 p3 Table 1 中的 **16 个拟建勘探孔坐标**进行相似变换配准（控制点未使用 2022 年补充勘察的实测坐标），残差均方根误差（root mean square error, RMSE）为 **0.107 m**，最大残差 **0.196 m**。
- **独立高程复核**：将 48 口具有 `Seg004 pp.52–62 Z (mOD)` 记录的监测井叠加到英国环境署（Environment Agency, EA）1 m 综合数字地形模型（digital terrain model, DTM）上，高程差 `DTM − Z` 的中位数为 **`+0.033 m`**，90% 在 **`0.10 m`** 以内，最大值为 **`0.34 m`**，表明 BNG 坐标系无系统偏移。
- **三处特殊勘探孔位置（经 Drawing 4/6/7 对照）**：
  1. **`BH036A`**：`BH036`（`V085`，`E=549068.9, N=182183.2`）旁约 2–3 m 处的补钻孔，无独立的矢量符号。Arup Drawing 6（砷）与 Drawing 7（铅）上两个钻孔的高值圈在 `V085` 处重叠，`Seg001 p.40` 亦将两个钻孔记为同一位置。坐标取 `V085`，工作不确定度档位为 **`3.0 m`**。
  2. **`BH053` 与 `TP006` 位置重合**：`V015`（`BH053`，Lambeth Group 钻孔圆点）为独立矢量符号，与 `V016`（`TP006` 探坑）的页面坐标完全重合，在 Drawing 4 栅格中被探坑符号遮挡。
  3. **`TP011 / TP011A`**：两个相距 0.5 m 的探坑符号（`V020 / V021`），在图面上无法区分；2020 年勘察化验表仅有 `TP011A`，故取 `V021`，档位为 `1.0 m`。
- **2022 年补充勘察的 22 个勘探孔**直接采用 `Phase2_GCRA_p0001-0100.pdf` pp.62–64 Delta-Simons Table 1 中的实测坐标。

**适用性**：常规勘探孔位置的图面恢复精度（约 0.5 m 以内）满足 5 m 网格定位的需要；`BH036A` 及靠近网格边界的勘探孔在网格化时需注意其在相邻元胞之间的归属。

## 数据来源

| 来源（除 DTM 外均位于 `01_资料/规划申请/21-00903-AOD_规划条件9a附件/`） | 用途 |
|---|---|
| `255788_AdditionalGI_Buildings.pdf` p3 Table 1 & p6 Drawing 1 | Route D：119 个 2020 年勘察矢量符号与 17 个拟建勘探孔控制点（16 个用于配准） |
| `GCRA_InitialRemediationStrategy_Seg001.pdf` p94 Drawing 4 & p96–97 Drawings 6–7 | Route C 栅格复核、勘探孔编号转录、`BH036/BH036A/TP044` 位置对照 |
| `Phase2_GCRA_p0001-0100.pdf` p62–64 Delta-Simons Table 1 | 2022 年补充勘察 22 个勘探孔的实测坐标（未经图面配准） |
| `GCRA_InitialRemediationStrategy_Seg004.pdf` p52–62 & p66–67、`Seg005.pdf` p1–7 | 49 口监测井标高 `Z (mOD)`（DTM 复核）与 9 张等水位线图（Route A） |
| `GCRA_InitialRemediationStrategy_Seg002–004.pdf` | 地下水浓度图（Route B） |
| `GCRA_InitialRemediationStrategy_Seg004.pdf` p8 Drawing 50 Site zones | 分区图配准与各勘探孔位置的底色取样（`work/zones_colour_samples.csv`） |
| `01_资料/公开数据/ea_lidar_composite_dtm_1m_site_bbox_wcs.tif` | EA 1 m 综合 DTM，独立高程复核 |

## 运行

```powershell
$PDFPY = "C:\Users\jiang\AppData\Local\Python\pythoncore-3.14-64\python.exe"
$ANAPY = "D:\anaconda3\python.exe"
& $PDFPY -X utf8 -I scripts\12_build_hole_coordinates.py
& $PDFPY -X utf8 -I scripts\15_dtm_and_zone_check.py --extract-z
& $ANAPY scripts\15_dtm_and_zone_check.py
```

## 输出与精度档位

- `data/recovered_hole_coordinates.csv`（122 行）、`data/phase2_hole_coordinates.csv`（22 行）、`data/holes_master.csv`（144 行）。
- `checks/coordinate_audit.csv`、`checks/coordinate_summary.txt`、`checks/dtm_elevation_check.csv`、`checks/dtm_and_zone_summary.txt`。

`coord_sigma_m` 为**面向 5 m 网格的工作不确定度档位**（未经测量误差传播计算）：

| 类别 | 行数 | 档位 | 依据 |
|---|---:|---:|---|
| Route D 矢量 + Route C 栅格复核 | 116 | 0.5 m | Route D 控制点 RMSE 0.107 m；Route C 独立比对 114 个勘探孔，RMSE 0.219 m、中位数 0.113 m、p95 0.417 m |
| Route D 无栅格复核 / 位置重合 / 0.5 m 歧义 | 5 | 1.0 m | `BH005/BH026/BH041` 经 Route A/B 复核为 0.2–1.4 m；`BH053`（`V015`）与 `TP006` 位置重合；`TP011A` 两个符号相距 0.5 m |
| 相邻补钻孔（无独立矢量符号） | 1 | 3.0 m | `BH036A` 在 `BH036`（`V085`）旁约 2–3 m |

Route A（等水位线图）14 个勘探孔：中位数 0.989 m，最大值 2.094 m；Route B（地下水浓度图）42 个勘探孔：中位数 0.404 m，最大值 2.471 m。

## 局限

- 119 个矢量符号的勘探孔编号读数依赖 `data_input/label_transcription_drawing4.csv`；除三处特殊勘探孔位置外，其余常规勘探孔未经第二人全部重读。
- Route D 控制点为 16 个拟建勘探孔坐标（未使用 2020 年勘察的实测坐标）；整体坐标系经 EA DTM 高程比对与 Route A/B/C 交叉核对，确认无大尺度偏移。
- `TP059–TP065` 的探槽分点编号（如 `TP062(1)`、`TP062(2)`）均对应单一探槽的中心符号。
- `Phase2_GCRA_p0001-0100.pdf` p76（Not to Scale 综合示意图）未做配准测试。
