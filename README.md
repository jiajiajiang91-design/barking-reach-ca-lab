# Fill History and Neural Cellular Automata: Barking Reach Interactive CA Lab

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jiajiajiang91-design/barking-reach-ca-lab/blob/main/Barking_Reach_CA_Lab_Colab.ipynb)

Companion interactive Cellular Automata Lab and reproducible evaluation data for the **CDRF 2027** (*Matter Intelligence*, UCL Bartlett) submission:

> **Fill History and Neural Cellular Automata: Made-Ground Contamination and Park Remediation at Barking Reach**

## One-Click Cloud Run (Google Colab — Recommended)

Click **[Open in Colab](https://colab.research.google.com/github/jiajiajiang91-design/barking-reach-ca-lab/blob/main/Barking_Reach_CA_Lab_Colab.ipynb)** above, then click the **`▶`** button on **Step 1** (~5 seconds). No local installation is needed:
- Click **`↗ 点击在新标签页全屏打开元胞自动机实验室 / Open Full-Screen CA Lab`** to interact in a full browser tab (or use the embedded window directly inside Colab).
- Step through the 24-step preset-rule diffusion CA and 16-step 732-parameter Reaction-Diffusion Neural Cellular Automaton (RD-NCA) on the 6,843-cell (5 m) Barking Reach grid, click any cell to inspect local Laplacian and hidden-unit activations, inspect `mlcommon.py` code, or launch custom cross-validation runs live.

## Local Run (Windows / macOS / Linux)

```bash
pip install numpy pandas scipy scikit-learn flask
python 11_实验室/lab/lab_server.py
```
Then open `http://127.0.0.1:8765` (on Windows, double-click `11_实验室/启动实验室.bat`).
