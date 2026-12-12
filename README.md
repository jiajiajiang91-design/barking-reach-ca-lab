# Fill History and Neural Cellular Automata: Made-Ground Contamination and Park Remediation at Barking Reach

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jiajiajiang91-design/barking-reach-ca-lab/blob/main/Barking_Reach_CA_Lab_Colab.ipynb)

**CDRF 2027 (*Matter Intelligence*, UCL Bartlett) — Full Reproducible Data, Figures & Interactive Cellular Automata Lab**  
**伦敦 Barking Reach 场地填土污染与公园修复规划：全套数据清洗、模型训练、图表与交互式元胞自动机实验室**

---

## 1. 快速入口 / Quick Access

| 核心内容 / Resource | 链接 / Link | 说明 / Description |
|---|---|---|
| **Google Colab 在线交互实验室** | **[▶ Open Interactive CA Lab in Colab](https://colab.research.google.com/github/jiajiajiang91-design/barking-reach-ca-lab/blob/main/Barking_Reach_CA_Lab_Colab.ipynb)** | 免安装一键运行：点击第 1 格 `▶`（约 5 秒），即可在浏览器全屏交互演示两类元胞自动机逐步演化、点选任意 5 m 元胞拆解计算或现场重新训练模型 |
| **投稿摘要排版定稿 (PDF, 4 页)** | [`00_写作/CDRF2027_Abstract_Barking_Reach.pdf`](00_写作/CDRF2027_Abstract_Barking_Reach.pdf) | 含 14 词英文标题、596 词英文摘要、关键词、10 篇参考文献与 3 张净版配图 |
| **中英对照摘要与逐项数字出处** | [`00_写作/摘要.md`](00_写作/摘要.md) | 英文摘要、中文对照及每一项数字对应的精确 CSV / 报告页码出处表 |
| **全文框架与假设检验总表** | [`00_写作/论文框架.md`](00_写作/论文框架.md) | 研究问题、核心假设四项检验成立条件总表（表 1）及五章全文结构 |
| **数据清洗与历史图层完整报告** | [`09_数据清洗与图层/README.md`](09_数据清洗与图层/README.md) | 2020 与 2022 年两次勘察（139 个勘探孔、133 个位置、208 个填土样品）清洗、深度分层与 33 个空间图层相关性检验（图 1–8） |
| **模型训练、消融与修复决策报告** | [`10_训练与对比/README.md`](10_训练与对比/README.md) | 四种主要方法交叉验证、100 m 空间分块、输入与邻域消融、稀疏钻孔实验及折外标定覆土情景评估（图 9–17） |

---

## 2. 仓库完整目录结构 / Repository Structure (`00`–`12`)

| 文件夹 / Folder | 内容说明 / Contents |
|---|---|
| [`00_写作/`](00_写作/) | 投稿摘要排版 PDF、中英文摘要及数字核验表、全文论文框架、PDF 生成脚本 |
| [`01_资料/`](01_资料/) | 场地资料总清单、规划申请文件目录及 Arup（2019, 2021, 2022）勘察报告逐页事实摘录（原始第三方大体积 PDF 因版权与体积未上传） |
| [`02_实测数据提取/`](02_实测数据提取/) | 从 2020 年场地勘察与 2022 年补充勘察报告提取全部土样化验表，双路径交叉核对并对标英国 C4SL 商业与公园筛选值 |
| [`03_孔位定位核实/`](03_孔位定位核实/) | 勘探孔国家网格坐标恢复、地面高程与分区边界复核 |
| [`04_BGS钻孔核对/`](04_BGS钻孔核对/) | 英国地质调查局（BGS）历史钻孔与 LiDAR 地形核查 |
| [`05_分区统计与空间检验/`](05_分区统计与空间检验/) | 四个分区统计汇总、区内空间检验与低/中/高三档污染分级 |
| [`06_网格与起始状态/`](06_网格与起始状态/) | 5 m × 5 m 场地网格（6,843 个元胞，17.07 ha 土体）与分区起始污染对照图 |
| [`07_场地污染全貌/`](07_场地污染全貌/) | 各污染物分布特征与物理/工程修复技术适用边界汇总 |
| [`08_修复推演/`](08_修复推演/) | 分期覆盖情景推演脚本与对照表 |
| [`09_数据清洗与图层/`](09_数据清洗与图层/) | 两次勘察填土样品清洗、深度分层（全深度 / `0–1.0 m` / `>1.0 m`）、33 个场地图层构建与相关性矩阵（**含全套图 1–8 中英文版**） |
| [`10_训练与对比/`](10_训练与对比/) | 分区中位数、规则型 CA、随机森林与 732 参数 RD-NCA 的交叉验证、消融诊断、全场预测图与修复覆盖决策（**含全套图 9–17 中英文版**） |
| [`11_实验室/`](11_实验室/) | 交互式元胞自动机实验室前后端代码（Flask + Canvas/SVG）、426,538 项数值一致性核验脚本及 Google Colab 在线笔记本 |
| [`12_复跑与校验/`](12_复跑与校验/) | 全流程复跑命令清单与全部 372 个可复现数据/代码文件的 `SHA256SUMS.txt` 校验表 |

---

## 3. 核心图表总览 / Key Figures Preview

### 3.1 数据清洗、历史填筑图层与相关性检验（对应投稿 Figure 1）
![图 8：实测污染、填筑图层与相关性矩阵](09_数据清洗与图层/figures/zh/fig08_data_layers_relations_zh.png)

### 3.2 模型输入编码、交叉验证设计与两类元胞自动机更新机制对照（图 9）
![图 9：模型输入与更新机制](10_训练与对比/figures/zh/fig09_inputs_and_model_zh.png)

### 3.3 四种方法的全场预测概率对比、输入源消融与特征重要性（对应投稿 Figure 2）
![图 12：四种方法全场预测与特征重要性](10_训练与对比/figures/zh/fig12_comparison_zh.png)

### 3.4 从研究假设到实验结果的七步验证总览（图 13）
![图 13：七步验证链总览](10_训练与对比/figures/zh/fig13_chain_overview_zh.png)

### 3.5 洁净覆盖土情景评估、折外召回率曲线与空间覆盖比例（对应投稿 Figure 3）
![图 17：修复覆盖决策](10_训练与对比/figures/zh/fig17_remediation_decision_zh.png)

---

## 4. 全部 18 张实验图表完整索引（图 1–17，中英文双版） / Complete Figure Index

### 第一部分：数据清洗、垂向异质性与空间图层（`09_数据清洗与图层/figures/`）

| 图号 | 图表主题 | 中文版 (PNG) | English (PNG) | 投稿净版 (`bare`) |
|---|---|---|---|---|
| **图 1** | 两次勘察数据完整性与检测项目覆盖率 | [中文版](09_数据清洗与图层/figures/zh/fig01_completeness_zh.png) | [English](09_数据清洗与图层/figures/fig01_completeness.png) | — |
| **图 2** | 填土污染物浓度分布、检出限与 C4SL 筛选值对照 | [中文版](09_数据清洗与图层/figures/zh/fig02_distributions_zh.png) | [English](09_数据清洗与图层/figures/fig02_distributions.png) | — |
| **图 3** | 钻孔内不同深度、同分区最近邻与跨分区尺度差异对比 | [中文版](09_数据清洗与图层/figures/zh/fig03_noise_by_scale_zh.png) | [English](09_数据清洗与图层/figures/fig03_noise_by_scale.png) | — |
| **图 4** | 133 个取样位置的实测浓度与污染等级空间分布 | [中文版](09_数据清洗与图层/figures/zh/fig04_measured_points_zh.png) | [English](09_数据清洗与图层/figures/fig04_measured_points.png) | — |
| **图 5a** | 工程档案图纸提取的历史填筑与扰动空间图层 | [中文版](09_数据清洗与图层/figures/zh/fig05a_layers_documents_zh.png) | [English](09_数据清洗与图层/figures/fig05a_layers_documents.png) | — |
| **图 5b** | 公开地理与环境数据集提取的空间图层 | [中文版](09_数据清洗与图层/figures/zh/fig05b_layers_public_zh.png) | [English](09_数据清洗与图层/figures/fig05b_layers_public.png) | — |
| **图 6** | 7 项实测污染指标之间的相关性矩阵 | [中文版](09_数据清洗与图层/figures/zh/fig06_indicator_correlation_zh.png) | [English](09_数据清洗与图层/figures/fig06_indicator_correlation.png) | — |
| **图 7** | 历史扰动变量与实测污染指标的分组响应与秩相关 | [中文版](09_数据清洗与图层/figures/zh/fig07_variable_indicator_zh.png) | [English](09_数据清洗与图层/figures/fig07_variable_indicator.png) | — |
| **图 8** | **实测污染、关键历史填筑图层与 17×7 相关性总图（投稿 Figure 1）** | [中文版](09_数据清洗与图层/figures/zh/fig08_data_layers_relations_zh.png) | [English](09_数据清洗与图层/figures/fig08_data_layers_relations.png) | [Bare](09_数据清洗与图层/figures/bare/fig08_data_layers_relations.png) |

<details>
<summary><b>点击展开直接浏览图 1–7 全部数据清洗与图层大图 / Click to expand Figures 1–7</b></summary>

![图 1](09_数据清洗与图层/figures/zh/fig01_completeness_zh.png)
![图 2](09_数据清洗与图层/figures/zh/fig02_distributions_zh.png)
![图 3](09_数据清洗与图层/figures/zh/fig03_noise_by_scale_zh.png)
![图 4](09_数据清洗与图层/figures/zh/fig04_measured_points_zh.png)
![图 5a](09_数据清洗与图层/figures/zh/fig05a_layers_documents_zh.png)
![图 5b](09_数据清洗与图层/figures/zh/fig05b_layers_public_zh.png)
![图 6](09_数据清洗与图层/figures/zh/fig06_indicator_correlation_zh.png)
![图 7](09_数据清洗与图层/figures/zh/fig07_variable_indicator_zh.png)

</details>

### 第二部分：元胞自动机与 RD-NCA 训练、对比、消融与修复决策（`10_训练与对比/figures/`）

| 图号 | 图表主题 | 中文版 (PNG) | English (PNG) | 投稿净版 (`bare`) |
|---|---|---|---|---|
| **图 9** | 15 个准入图层、交叉验证划分及规则型 CA 与 RD-NCA 更新机制对照 | [中文版](10_训练与对比/figures/zh/fig09_inputs_and_model_zh.png) | [English](10_训练与对比/figures/fig09_inputs_and_model.png) | [Bare](10_训练与对比/figures/bare/fig09_inputs_and_model.png) |
| **图 10** | RD-NCA 训练收敛曲线与两类元胞自动机逐步演化动态 | [中文版](10_训练与对比/figures/zh/fig10_learning_zh.png) | [English](10_训练与对比/figures/fig10_learning.png) | — |
| **图 11** | 5 折交叉验证：各方法在留出测试位置上的技能得分、散点与校准曲线 | [中文版](10_训练与对比/figures/zh/fig11_held_out_zh.png) | [English](10_训练与对比/figures/fig11_held_out.png) | — |
| **图 12** | **四种方法全场超标概率图、非回填边缘差值与特征重要性（投稿 Figure 2）** | [中文版](10_训练与对比/figures/zh/fig12_comparison_zh.png) | [English](10_训练与对比/figures/fig12_comparison.png) | [Bare](10_训练与对比/figures/bare/fig12_comparison.png) |
| **图 13** | 从研究假设到实验结果的七步验证总览 | [中文版](10_训练与对比/figures/zh/fig13_chain_overview_zh.png) | [English](10_训练与对比/figures/fig13_chain_overview.png) | — |
| **图 14** | 空间自相关前提检验与预设/训练型两类元胞自动机逐折对比 | [中文版](10_训练与对比/figures/zh/fig14_premise_and_rule_zh.png) | [English](10_训练与对比/figures/fig14_premise_and_rule.png) | — |
| **图 15** | RD-NCA 预测表现来源分解：输入源消融、关闭邻域重训与孔周响应 | [中文版](10_训练与对比/figures/zh/fig15_source_of_gain_zh.png) | [English](10_训练与对比/figures/fig15_source_of_gain.png) | [Bare](10_训练与对比/figures/bare/fig15_source_of_gain.png) |
| **图 16** | 超参数敏感性、钻孔内垂向方差分解与浅部黑色灰渣填土外部核验 | [中文版](10_训练与对比/figures/zh/fig16_model_and_material_zh.png) | [English](10_训练与对比/figures/fig16_model_and_material.png) | [Bare](10_训练与对比/figures/bare/fig16_model_and_material.png) |
| **图 17** | **全深度 600 mm 洁净覆土情景曲线、15 折空间覆盖比例与分层土方结论（投稿 Figure 3）** | [中文版](10_训练与对比/figures/zh/fig17_remediation_decision_zh.png) | [English](10_训练与对比/figures/fig17_remediation_decision.png) | [Bare](10_训练与对比/figures/bare/fig17_remediation_decision.png) |

<details>
<summary><b>点击展开直接浏览图 10、11、14、15、16 全部训练与消融诊断大图 / Click to expand Figures 10, 11, 14–16</b></summary>

![图 10](10_训练与对比/figures/zh/fig10_learning_zh.png)
![图 11](10_训练与对比/figures/zh/fig11_held_out_zh.png)
![图 14](10_训练与对比/figures/zh/fig14_premise_and_rule_zh.png)
![图 15](10_训练与对比/figures/zh/fig15_source_of_gain_zh.png)
![图 16](10_训练与对比/figures/zh/fig16_model_and_material_zh.png)

</details>
