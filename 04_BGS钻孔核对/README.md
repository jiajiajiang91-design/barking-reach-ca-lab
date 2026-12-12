# 04 BGS 钻孔核对与 LIDAR 负地形核查

## 结论

1. **场地范围内的英国地质调查局（British Geological Survey, BGS）钻孔扫描件共 67 份 PDF**；已读取 **55 条**，未读取 **12 条**（列于 `checks/bgs_unread_onsite.csv`：9 条 CTRL、2 条 Ford Motor 深钻孔、1 条 Chequers Lane 137 m 深钻孔）。
2. **41 条 `POWER STATION` 记录与 Arup `PRA_001`（2019）Table 7 所列 1991/92 年 Balfour Beatty 勘察在钻孔与地层层面相符**（4 个 PB + 16 个 EB + 15 个 EP [含 EP5A] + 6 个 EC），项目名、承包商（Foundation & Exploration Services）、日期与勘探孔编号系列均一致。可作为 Made Ground 厚度的独立参考：1991 年勘察中位数 **2.25 m**（0.7–3.85 m，n=4）；1992 年勘察中位数 **1.6 m**（0.75–5.8 m，n=37）。
3. **激光雷达（light detection and ranging, LIDAR）地形中 `-9.705 mOD` 的低洼处为原电厂冷却水泵房的竖井**，与 Dagenham Breach 水面分属两处：
   - `<-2 mOD` 的 420 个像元（`E 549114.5–549140.5, N 182238.5–182257.5`）位于场地内部，四周为 `+1.5 ~ +2.2 mOD` 的陆地；叠加到 Arup Drawing 4 航拍底图后，与原电厂圆形冷却水泵房/取水井结构的位置重合。
   - 2023 年两条冷却水隧道沿线井位连线的延长线距该片像元的中心分别为 6.4 m 和 8.9 m（`checks/lidar_pit_tunnel_alignment.txt`）。
   - 文字依据：Arup 2021 年报告第 1 段 p.74 记述 "fill existing voids on site, including basements of the turbine hall on site and the pump station structure for the cooling water tunnels"。
   - Dagenham Breach 水面为 `<0 mOD` 的另一个连通区域：位于东北角，共 20,680 个像元（`E 549204.5–549349.5, N 182519.5–182725.5`，`-0.362 ~ 0.000 mOD`），距泵房约 260 m。
   - 其余像元（`>= -2 mOD`，n=474,580）的分位数：`min=-1.966`, `p5=0.545`, `p25=1.612`, `median=1.962`, `p75=3.464`, `p95=5.250`, `max=22.643 mOD`。
   - 本研究的对象为 2019 年的场地状态，该处当时为泵房构筑物；LIDAR 综合地形数据记录的是拆除后的坑体。

## 数据来源

| 来源 | 用途 |
|---|---|
| `01_资料/公开数据/bgs_onshoreboreholeindex_bbox500m.csv` | 268 条 BGS 钻孔索引记录（其中 67 条位于场地 bbox 内） |
| `01_资料/公开数据/bgs_scan_samples/` | 67 份场地范围内的 BGS 扫描 PDF 与 1 份 `bgs_scan_manifest.csv` |
| `checks/readings/readings_A–F.csv` | 55 条 BGS 扫描件的人工读数底稿 |
| `01_资料/规划申请/20-01094-FULL_规划申请附件/PRA_001.pdf` p.27 | Arup Table 7：1991/92 年 Balfour Beatty 勘察信息 |
| `01_资料/公开数据/ea_lidar_composite_dtm_1m_site_bbox_wcs.tif` | EA 1 m 综合 DTM（EPSG:27700，500 × 950 px） |
| `01_资料/规划申请/24-00965-AOD_规划条件9de验收/验收报告附录_300489-300517` 中 Ecologia 2023 年第一阶段成井报告 | 两条隧道沿线 8 口井的坐标（钻孔记录表头） |

## 运行

```powershell
D:\anaconda3\python.exe scripts\07_bgs_join.py
D:\anaconda3\python.exe scripts\06_lidar_negative.py
D:\anaconda3\python.exe -X utf8 -I scripts\08_pit_vs_tunnel_wells.py
```

## 输出

- `data/bgs_holes.csv`（55 行）、`checks/bgs_1991_92_join.csv`（41 行）、`checks/bgs_unread_onsite.csv`（12 行）、`checks/bgs_summary.txt`。
- `checks/lidar_negative_cells.csv`（420 行）、`checks/lidar_summary.txt`、`checks/lidar_pit_tunnel_alignment.txt`。

## 局限

1. **1992 年勘察的子集**：Arup Table 7 记载 1992 年勘察共 33 个钻孔、14 个探坑；BGS 公开扫描件仅包含其中 16 个 EB、15 个 EP（含 EP5A）、6 个 EC（`EB2、EB4、EB13–EB23` 等缺失）。
2. **未做 `PRA_015` 1991/92 年化验数据的样品级对照**：`PRA_015.pdf` pp.58–71 为文字识别质量很差的旧扫描化验表，本文件夹仅做了钻孔与地层层面的对照。1991–92 年勘察早于电厂建设（其后外运挖方 346,000 吨），且已有 2020 年场地勘察与 2022 年补充勘察的实测数据，旧化验浓度仅作地层参考。
3. **12 条场地范围内的 BGS 扫描件未读取**：见 `checks/bgs_unread_onsite.csv`（均为 1989 年 CTRL 或周边深钻孔，不属于 1991/92 年勘察）。
4. **Made Ground 厚度的括号记法**：`EB3` 原记录为 `1.50 (2.00 if the POSSIBLE MADE GROUND layer is included)`，`mg_thickness_m` 取第一个数值 `1.5`，原文完整保留在 `mg_thickness_printed` 中。
