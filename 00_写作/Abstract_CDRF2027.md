# Fill History and Neural Cellular Automata: Made-Ground Contamination and Park Earthworks at Barking Reach

*DigitalFUTURES CDRF 2027 · Conference Theme: Matter Intelligence (UCL Bartlett)*  
*Formatted 4-page PDF with figures: [`CDRF2027_Abstract_Barking_Reach.pdf`](CDRF2027_Abstract_Barking_Reach.pdf)*

## Abstract

At East London's former Barking Power Station, 18th–20th-century reclamation and Dagenham Breach infilling left made ground up to 15 m thick, with shallow rubble, redistributed fill, hardstanding, and black ashy fill overlying deeper deposits (cohesive fill generally below 1.0 m). The 2021 commercial proposal would have sealed 88% of the site beneath buildings and hardstanding, limiting 600 mm cover to 12% soft landscaping. To examine how fill properties constrain earthworks without extensive hard cover, a hypothetical public-park scenario across 17.07 ha of soil (exceedances rising from 16/133 to 30/133) tests whether fill history guides excavation, in-situ retention, and cover.

This study compiled 208 made-ground sample measurements (2020, 2022 investigations), mapped them to 133 locations on a 5 m grid (6,843 cells), and integrated 15 archival and topographic layers from 1992–2021 drawings and public records. Public-park Category 4 Screening Level exceedances (arsenic, lead, benzo(a)pyrene) were assessed across all depths, 0–1.0 m (91 locations), and below 1.0 m (69 locations, 27 overlapping). Eight-neighbour reaction-diffusion neural cellular automata (RD-NCA) were compared against 24-step source-prior diffusion cellular automata (CA), random forest, and zone median (plus zero-layer nearest-neighbour CA) under three-repeat five-fold cross-validation, five-fold 100 m blocks, and out-of-fold 600 mm cover scenarios.

Historical infill corresponded closely to deeper contamination, showing little relation to shallow exceedances (Figure 1a–b). Below 1.0 m, 18/26 locations (69.2%) inside mapped infill exceeded park criteria versus 6/43 (14.0%) outside; 0–1.0 m rates were 1/10 (10.0%) and 9/81 (11.1%). Four methods performed near chance at 0–1.0 m (pooled area under the receiver operating characteristic curve, AUC 0.49–0.55), while random validation reached 0.79–0.84 AUC below 1.0 m and +0.27 whole-column level skill (error reduction) for RD-NCA and source-prior CA (zero-layer CA: −0.44). Across 100 m blocks, whole-column AUC held at 0.75–0.77, whereas below 1.0 m source-prior CA (0.74) and random forest (0.76) generalised more stably than RD-NCA (0.62) (Figure 1c). Without preset weights, zone and mapped infill were RD-NCA's most influential inputs, and site layers alone matched full-model level-error reduction (Figure 2).

In indicative whole-column 600 mm cover scenarios (90% target recall, 15 splits), RD-NCA achieved 88.9% held-out recall at 10.50 ha mean cover (5.05–16.79 ha; 62,970 m³; baselines 10.91–12.60 ha), or 13.65 ha (85.9% recall) with trace asbestos. Below 1.0 m, at 90% target recall, mean delineated areas ranged from 4.38 to 6.18 ha across methods (Figure 3).

At Barking Reach, fill history informs depth-specific park earthworks. Within mapped infill, grading alternatives avoiding deep excavation warrant consideration. Along the Dagenham Breach margin, zone-median and RD-NCA models estimated 0.63 and 0.23 mean exceedance probabilities across 213 unsampled cells (Figure 2b). This disagreement identifies a priority area for deep investigation. Surface 600 mm cover still requires shallow sampling.

## Keywords

Made ground; Fill history; Neural cellular automata; Brownfield remediation; Earthwork material flows

## Submission Figures

- **Figure 1.** Depth-stratified exceedances, Dagenham Breach margin (213 cells), infill rates, and pooled ROC-AUC. ([View clean figure](../10_训练与对比/figures/bare/fig18_depth_stratification.png))
- **Figure 2.** Four-method exceedance probabilities (5 m grid), RD-NCA minus zone-median difference, input ablation, and layer importance. ([View clean figure](../10_训练与对比/figures/bare/fig12_comparison.png))
- **Figure 3.** Out-of-fold 600 mm cover curves (with and without asbestos) and 15-split cover shares at 90% recall. ([View clean figure](../10_训练与对比/figures/bare/fig17_remediation_decision.png))

## References

- Arup (2019). *Barking Power Station: Ground Contamination Preliminary Risk Assessment and Site Investigation Scheme*. LBBD 20/01094/FULL.
- Arup (2021). *Barking Power Station: Ground Contamination Risk Assessment and Initial Remediation Strategy*. LBBD 21/00903/AOD.
- Arup (2022). *Barking Power Station: Phase 2 Ground Contamination Risk Assessment*. LBBD 21/00903/AOD.
- CL:AIRE (2014). *Development of Category 4 Screening Levels for Assessment of Land Affected by Contamination* (SP1010). London.
- Mordvintsev, A., Randazzo, E., Niklasson, E., & Levin, M. (2020). Growing neural cellular automata. *Distill*, 5(2), e23.
