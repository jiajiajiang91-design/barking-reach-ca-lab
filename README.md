# Material-Informed Computational Design of Park Earthworks: Made-Ground Stratigraphy and Fill History at Barking Reach

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jiajiajiang91-design/barking-reach-ca-lab/blob/main/Barking_Reach_CA_Lab_Colab.ipynb)

Submitted abstract, animated presentation, data pipeline, RD-NCA training code, supporting working figures and an interactive cellular automata lab for the **DigitalFUTURES CDRF 2027** (*Matter Intelligence*, UCL Bartlett) abstract submission. The submitted abstract (15 December 2026) examines how depth-specific material information and fill history inform grading and clean-cover decisions for a 17.07 ha unsealed park.

---

## 1. Quick Links

| Resource | Link | Description |
|---|---|---|
| **Animated Presentation (web page)** | **[▶ Open the presentation](https://jiajiajiang91-design.github.io/barking-reach-ca-lab/)** · source: [`13_实验过程动画/01_数字孪生展示网页`](13_实验过程动画/01_数字孪生展示网页/index.html) | Five-part 3D walkthrough of fill history, borehole sampling, RD-NCA inference and depth-specific clean-cover earthworks; runs in the browser, English by default with a Chinese toggle |
| **Submitted Abstract (PDF, 15 Dec 2026)** | [`00_写作/CDRF2027_Abstract_Barking_Reach.pdf`](00_写作/CDRF2027_Abstract_Barking_Reach.pdf) | Title, abstract, keywords, three figures and six references as submitted |
| **Submitted Abstract (Markdown)** | [`00_写作/CDRF2027_Abstract_Barking_Reach.md`](00_写作/CDRF2027_Abstract_Barking_Reach.md) | Plain-text source of the submitted abstract; `00_写作/scripts/build_pdf.py` typesets it with the vector figures in `00_写作/figures/en/` |
| **Interactive Cellular Automata Lab (Google Colab)** | **[▶ Open in Google Colab](https://colab.research.google.com/github/jiajiajiang91-design/barking-reach-ca-lab/blob/main/Barking_Reach_CA_Lab_Colab.ipynb)** | Run Cell 1 (~5 s) to launch the interactive web application in Colab or a full-screen browser tab with zero local setup |
| **RD-NCA Implementation** | [`10_训练与对比/scripts/mlcommon.py`](10_训练与对比/scripts/mlcommon.py) | Self-contained NumPy implementation of the 732-parameter reaction-diffusion NCA (zero-flux graph Laplacian, directional gradients, BPTT, AdamW), with the reference models used during development |
| **SHA-256 Reproducibility Checksums** | [`12_复跑与校验/SHA256SUMS.txt`](12_复跑与校验/SHA256SUMS.txt) | Cryptographic hashes verifying all 373 reproducible tables, logs, and scripts |

---

## 2. Submitted Figures

### Figure 1 — Public-park exceedances by depth and mapped infill, with lead profiles
![Figure 1: Public-park exceedances by depth and mapped infill, with lead profiles](00_写作/figures/en/Figure1_material_regimes.png)

### Figure 2 — RD-NCA exceedance probability, Dagenham Breach detail, and input evaluation
![Figure 2: RD-NCA exceedance probability, Dagenham Breach detail, and input evaluation](00_写作/figures/en/Figure2_rdnca_completion.png)

### Figure 3 — Clean-cover volumes by depth and section A–A′ across mapped infill
![Figure 3: Clean-cover volumes by depth and section A–A′ across mapped infill](00_写作/figures/en/Figure3_earthwork_design.png)

Vector versions: [`00_写作/figures/en/`](00_写作/figures/en/).

---

## 3. Supporting Working Figures (Figures 1–18, English)

Working figures produced during data preparation and model development. They document the checks behind the submitted abstract; the abstract itself uses only the three figures above.

### Part I: Data Cleaning, Vertical Heterogeneity, and Archival Site Layers (`09_数据清洗与图层/figures/`)

| Figure | Topic | Full Figure (PNG) | Vector (PDF) | Clean Submission (`bare`) |
|---|---|---|---|---|
| **Figure 1** | Sample completeness and determinand coverage across the 2020 and 2022 investigations | [PNG](09_数据清洗与图层/figures/fig01_completeness.png) | [PDF](09_数据清洗与图层/figures/fig01_completeness.pdf) | - |
| **Figure 2** | Contaminant concentration distributions, detection limits, and C4SL screening criteria | [PNG](09_数据清洗与图层/figures/fig02_distributions.png) | [PDF](09_数据清洗与图层/figures/fig02_distributions.pdf) | - |
| **Figure 3** | Concentration differences by spatial scale: within-borehole depths, nearest neighbours, and zones | [PNG](09_数据清洗与图层/figures/fig03_noise_by_scale.png) | [PDF](09_数据清洗与图层/figures/fig03_noise_by_scale.pdf) | - |
| **Figure 4** | Spatial distribution of measured concentrations and contamination levels across 133 locations | [PNG](09_数据清洗与图层/figures/fig04_measured_points.png) | [PDF](09_数据清洗与图层/figures/fig04_measured_points.pdf) | - |
| **Figure 5a** | Spatial layers digitized from 1992–2021 engineering and planning drawings | [PNG](09_数据清洗与图层/figures/fig05a_layers_documents.png) | [PDF](09_数据清洗与图层/figures/fig05a_layers_documents.pdf) | - |
| **Figure 5b** | Spatial layers extracted from public historical, geological, and LiDAR datasets | [PNG](09_数据清洗与图层/figures/fig05b_layers_public.png) | [PDF](09_数据清洗与图层/figures/fig05b_layers_public.pdf) | - |
| **Figure 6** | Pairwise rank correlations among the seven measured contamination indicators | [PNG](09_数据清洗与图层/figures/fig06_indicator_correlation.png) | [PDF](09_数据清洗与图层/figures/fig06_indicator_correlation.pdf) | - |
| **Figure 7** | Grouped responses and Spearman correlations between disturbance variables and measured indicators | [PNG](09_数据清洗与图层/figures/fig07_variable_indicator.png) | [PDF](09_数据清洗与图层/figures/fig07_variable_indicator.pdf) | - |
| **Figure 8** | Summary of measured levels, key archival layers, and 17 × 7 rank correlations | [PNG](09_数据清洗与图层/figures/fig08_data_layers_relations.png) | [PDF](09_数据清洗与图层/figures/fig08_data_layers_relations.pdf) | [Bare PNG](09_数据清洗与图层/figures/bare/fig08_data_layers_relations.png) |

<details>
<summary><b>Click to expand and view Figures 1–7 inline</b></summary>

![Figure 1](09_数据清洗与图层/figures/fig01_completeness.png)
![Figure 2](09_数据清洗与图层/figures/fig02_distributions.png)
![Figure 3](09_数据清洗与图层/figures/fig03_noise_by_scale.png)
![Figure 4](09_数据清洗与图层/figures/fig04_measured_points.png)
![Figure 5a](09_数据清洗与图层/figures/fig05a_layers_documents.png)
![Figure 5b](09_数据清洗与图层/figures/fig05b_layers_public.png)
![Figure 6](09_数据清洗与图层/figures/fig06_indicator_correlation.png)
![Figure 7](09_数据清洗与图层/figures/fig07_variable_indicator.png)

</details>

### Part II: Cellular Automata & RD-NCA Training, Ablations, and Remediation Decisions (`10_训练与对比/figures/`)

| Figure | Topic | Full Figure (PNG) | Vector (PDF) | Clean Submission (`bare`) |
|---|---|---|---|---|
| **Figure 9** | 15 screened input layers, cross-validation split design, and CA vs RD-NCA update mechanisms | [PNG](10_训练与对比/figures/fig09_inputs_and_model.png) | [PDF](10_训练与对比/figures/fig09_inputs_and_model.pdf) | [Bare PNG](10_训练与对比/figures/bare/fig09_inputs_and_model.png) |
| **Figure 10** | RD-NCA training convergence curves and step-by-step spatial evolution (0–16 and 0–24 steps) | [PNG](10_训练与对比/figures/fig10_learning.png) | [PDF](10_训练与对比/figures/fig10_learning.pdf) | - |
| **Figure 11** | Held-out five-fold cross-validation skill scores, scatter plots, and probability calibration | [PNG](10_训练与对比/figures/fig11_held_out.png) | [PDF](10_训练与对比/figures/fig11_held_out.pdf) | - |
| **Figure 12** | Site-wide exceedance probabilities from the development models, margin difference, and importance | [PNG](10_训练与对比/figures/fig12_comparison.png) | [PDF](10_训练与对比/figures/fig12_comparison.pdf) | [Bare PNG](10_训练与对比/figures/bare/fig12_comparison.png) |
| **Figure 13** | Seven-step hypothesis verification summary from autocorrelation testing to cover allocation | [PNG](10_训练与对比/figures/fig13_chain_overview.png) | [PDF](10_训练与对比/figures/fig13_chain_overview.pdf) | - |
| **Figure 14** | Spatial autocorrelation premise test and split-by-split comparison of rule-based and neural CA | [PNG](10_训练与对比/figures/fig14_premise_and_rule.png) | [PDF](10_训练与对比/figures/fig14_premise_and_rule.pdf) | - |
| **Figure 15** | Decomposition of RD-NCA predictive gain: input ablation, zero-flux neighbour ablation, and local response | [PNG](10_训练与对比/figures/fig15_source_of_gain.png) | [PDF](10_训练与对比/figures/fig15_source_of_gain.pdf) | [Bare PNG](10_训练与对比/figures/bare/fig15_source_of_gain.png) |
| **Figure 16** | Hyperparameter sensitivity, within-borehole vertical variance decomposition, and black ashy fill check | [PNG](10_训练与对比/figures/fig16_model_and_material.png) | [PDF](10_训练与对比/figures/fig16_model_and_material.pdf) | [Bare PNG](10_训练与对比/figures/bare/fig16_model_and_material.png) |
| **Figure 17** | Out-of-fold 600 mm clean-cover area curves and 15-split spatial assignment maps | [PNG](10_训练与对比/figures/fig17_remediation_decision.png) | [PDF](10_训练与对比/figures/fig17_remediation_decision.pdf) | [Bare PNG](10_训练与对比/figures/bare/fig17_remediation_decision.png) |
| **Figure 18** | Depth-stratified exceedances, infill contrast, verification margin, and pooled ROC-AUC across horizons | [PNG](10_训练与对比/figures/fig18_depth_stratification.png) | [PDF](10_训练与对比/figures/fig18_depth_stratification.pdf) | [Bare PNG](10_训练与对比/figures/bare/fig18_depth_stratification.png) |

<details>
<summary><b>Click to expand and view Figures 8–18 inline</b></summary>

![Figure 8](09_数据清洗与图层/figures/fig08_data_layers_relations.png)
![Figure 9](10_训练与对比/figures/fig09_inputs_and_model.png)
![Figure 10](10_训练与对比/figures/fig10_learning.png)
![Figure 11](10_训练与对比/figures/fig11_held_out.png)
![Figure 14](10_训练与对比/figures/fig14_premise_and_rule.png)
![Figure 15](10_训练与对比/figures/fig15_source_of_gain.png)
![Figure 16](10_训练与对比/figures/fig16_model_and_material.png)
![Figure 12](10_训练与对比/figures/fig12_comparison.png)
![Figure 13](10_训练与对比/figures/fig13_chain_overview.png)
![Figure 17](10_训练与对比/figures/fig17_remediation_decision.png)
![Figure 18](10_训练与对比/figures/fig18_depth_stratification.png)

</details>

---

## 4. Pipeline Modules (`00`–`12`)

| Directory | Module Role |
|---|---|
| [`00_写作/`](00_写作/) | Submitted abstract (PDF and Markdown), the three submitted figures (`figures/en/`), and the PDF builder (`scripts/build_pdf.py`) |
| [`01_资料/`](01_资料/) | Source inventory and verbatim factual digests of Arup (2019, 2021, 2022) geo-environmental reports (third-party raw PDFs excluded) |
| [`02_实测数据提取/`](02_实测数据提取/) | Dual-route extraction and verification of 2020 and 2022 laboratory soil results against UK C4SL criteria |
| [`03_孔位定位核实/`](03_孔位定位核实/) | British National Grid coordinate recovery, ground elevation checks, and zone assignment verification |
| [`04_BGS钻孔核对/`](04_BGS钻孔核对/) | British Geological Survey archival borehole and LiDAR elevation cross-checks |
| [`05_分区统计与空间检验/`](05_分区统计与空间检验/) | Zone-level statistical summaries, permutation tests, and ordinal contamination grading |
| [`06_网格与起始状态/`](06_网格与起始状态/) | 5 m × 5 m site grid (6,843 cells; 17.07 ha soil) and baseline zone maps |
| [`07_场地污染全貌/`](07_场地污染全貌/) | Contaminant profile synthesis and physical/engineered remediation applicability |
| [`08_修复推演/`](08_修复推演/) | Multi-stage cover scenario simulation scripts and comparison tables |
| [`09_数据清洗与图层/`](09_数据清洗与图层/) | Made-ground sample cleaning, depth stratification (`0–1.0 m` vs `>1.0 m`), 33 spatial layers, and rank-correlation screening (Figures 1–8) |
| [`10_训练与对比/`](10_训练与对比/) | Cross-validation, 100 m spatial blocks, input ablations, sparse-borehole experiments, and out-of-fold cover scenarios (Figures 9–18) |
| [`11_实验室/`](11_实验室/) | Local/Colab interactive Flask + HTML5 Canvas Cellular Automata Lab and 426,538-value consistency checker (`check_main_settings.py`) |
| [`12_复跑与校验/`](12_复跑与校验/) | End-to-end reproduction commands and `SHA256SUMS.txt` verifier (`checksums.py`) |
| [`13_实验过程动画/`](13_实验过程动画/) | Animated web presentation (static HTML, three.js), published with GitHub Pages |

## 5. Local Execution

```bash
pip install numpy pandas scipy scikit-learn flask
python 11_实验室/lab/lab_server.py
```
Open `http://127.0.0.1:8765` in a browser (or launch instantly in the cloud via **[Google Colab](https://colab.research.google.com/github/jiajiajiang91-design/barking-reach-ca-lab/blob/main/Barking_Reach_CA_Lab_Colab.ipynb)**).
