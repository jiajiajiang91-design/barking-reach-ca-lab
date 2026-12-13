# Fill History and Neural Cellular Automata: Made-Ground Contamination and Park Earthworks at Barking Reach

*DigitalFUTURES CDRF 2027 · Conference Theme: Matter Intelligence (UCL Bartlett)*  
*Formatted 4-page PDF with figures: [`CDRF2027_Abstract_Barking_Reach.pdf`](CDRF2027_Abstract_Barking_Reach.pdf)*

## Abstract

At the former Barking Power Station, east London, eighteenth- to twentieth-century reclamation and Dagenham Breach infilling left made ground up to 15 m thick, where shallow demolition rubble, construction-redistributed fill, hardstanding, and black ashy fill overlie deeper deposits with cohesive fill generally below 1.0 m. A 2021 commercial proposal sealed 88% of the site, limiting 600 mm clean cover to 12% soft landscaping (16/133 commercial exceedances). An unsealed public-park scenario exposes all 17.07 ha of soil (30/133 park exceedances), posing a *Matter Intelligence* earthwork question: how fill history guides cell-by-cell excavation, soil retention, and cover allocation.

Site investigations (2020, 2022) yielded 208 made-ground samples at 133 locations on a 5 m grid (6,843 cells), paired with 15 archival and topographic layers (1992–2021). Samples were assessed across all depths, upper fill (0–1.0 m; 91 locations), and deeper fill (below 1.0 m; 69 locations, 27 overlapping) against public-park Category 4 Screening Levels for arsenic, lead, and benzo(a)pyrene. Eight-neighbour reaction-diffusion neural cellular automata (RD-NCA) were compared with 24-step source-prior diffusion cellular automata (CA), random forest, and zone median (plus zero-layer nearest-neighbour CA) under stratified five-fold cross-validation (three repeats), 100 m blocks, and out-of-fold 600 mm cover scenarios.

Historical infill corresponded closely to deeper contamination while showing little relation to shallow exceedances (Figure 1). Below 1.0 m, 18/26 locations (69.2%) inside mapped infill exceeded park criteria versus 6/43 (14.0%) outside; at 0–1.0 m, rates were 1/10 (10.0%) and 9/81 (11.1%). All four methods performed near chance at 0–1.0 m (pooled area under the receiver operating characteristic curve, AUC 0.49–0.55), whereas random validation reached 0.79–0.84 AUC below 1.0 m and +0.27 level skill (error reduction) whole-column for RD-NCA and source-prior CA (−0.44 for zero-layer CA). Without preset weights, RD-NCA identified zone and historical infill boundaries without single-cell speckle and led at 20 sparse locations (0.82 mean AUC) (Figure 2). Across 100 m blocks, all four methods held 0.75–0.77 whole-column AUC; on the 69-location deep subset, source-prior CA (0.74) and random forest (0.76) generalised more stably than RD-NCA (0.62).

In an indicative whole-column 600 mm cover scenario targeting 90% recall across 15 splits, RD-NCA achieved 88.9% held-out recall with 10.50 ha mean cover (5.05–16.79 ha; 62,970 m³; baselines 10.91–12.60 ha), rising to 13.65 ha (85.9% recall) with trace asbestos; below 1.0 m, 90%-recall delineation averaged 4.38–6.18 ha across methods (Figure 3).

At Barking Reach, fill-history CA models separate two design regimes: comparing cut-free park grading across mapped deep infill and prioritising deep verification along 213 un-infilled Dagenham Breach margin cells (probability lowered from 0.63 to 0.23), while basing surface 600 mm cover on shallow sampling.

## Keywords

Made ground; Fill history; Neural cellular automata; Brownfield remediation; Earthwork material flows

## Submission Figures

- **Figure 1.** Park-criteria exceedances by depth, Dagenham Breach verification margin (213 cells), exceedance rates by infill, and pooled ROC-AUC across validation schemes. ([View clean figure](../10_训练与对比/figures/bare/fig18_depth_stratification.png))
- **Figure 2.** Site-wide exceedance probabilities across the four methods (5 m grid), RD-NCA minus zone-median difference, input ablation, and layer importance. ([View clean figure](../10_训练与对比/figures/bare/fig12_comparison.png))
- **Figure 3.** Out-of-fold 600 mm clean-cover curves (chemical criteria and with asbestos) and 15-split cover proportions at 90% target recall. ([View clean figure](../10_训练与对比/figures/bare/fig17_remediation_decision.png))

## References

- Arup (2019). *Barking Power Station: Ground Contamination Preliminary Risk Assessment and Site Investigation Scheme*. LBBD 20/01094/FULL.
- Arup (2021). *Barking Power Station: Ground Contamination Risk Assessment and Initial Remediation Strategy*. LBBD 21/00903/AOD.
- Arup (2022). *Barking Power Station: Phase 2 Ground Contamination Risk Assessment*. LBBD 21/00903/AOD.
- CL:AIRE (2014). *Development of Category 4 Screening Levels for Assessment of Land Affected by Contamination* (SP1010). London.
- Mordvintsev, A., Randazzo, E., Niklasson, E., & Levin, M. (2020). Growing neural cellular automata. *Distill*, 5(2), e23.
