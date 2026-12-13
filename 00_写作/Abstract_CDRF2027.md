# Fill History and Neural Cellular Automata: Made-Ground Contamination and Park Earthworks at Barking Reach

*DigitalFUTURES CDRF 2027 · Conference Theme: Matter Intelligence (UCL Bartlett)*  
*Formatted 4-page PDF with figures: [`CDRF2027_Abstract_Barking_Reach.pdf`](CDRF2027_Abstract_Barking_Reach.pdf)*

## Abstract

At East London's former Barking Power Station, historic reclamation and Dagenham Breach infilling left up to 15 m of made ground, where shallow rubble, redistributed fill, hardstanding, and ashy fill overlie deeper deposits with cohesive fill generally below 1.0 m. A 2021 commercial proposal would have sealed 88% of the site, limiting 600 mm cover to 12% soft landscaping. To examine earthworks without extensive hardstanding, this study models a hypothetical public park across 17.07 ha of soil (30/133 park exceedances versus 16/133 commercial), asking how fill history guides grading, in-situ retention, and cover.

This study compiled 208 made-ground sample measurements (2020, 2022), mapped them onto a 5 m grid (6,843 cells, 133 locations), and integrated 15 archival and topographic layers (1992–2021). Separating reworked surface fill from deeper deposits, the analysis assessed public-park Category 4 Screening Level exceedances (arsenic, lead, benzo(a)pyrene) across whole columns, 0–1.0 m (91 locations), and below 1.0 m (69 locations, 27 overlapping). To compare learned spatial dynamics with preset rules and non-spatial baselines, the evaluation tested an eight-neighbour reaction-diffusion neural cellular automaton (RD-NCA) against a source-prior rule-based cellular automaton (CA), random forest, and zone baseline under five-fold cross-validation repeated three times and five-fold 100 m spatial-block validation.

Depth stratification separated two material regimes (Figure 1a–b): below 1.0 m, 18/26 locations (69.2%) inside mapped infill exceeded park criteria versus 6/43 (14.0%) outside, whereas reworked 0–1.0 m fill showed unmapped scatter (10.0% versus 11.1%). Cross-validation confirmed this split (Figure 1c): random-validation pooled area under the receiver operating characteristic curve (AUC) reached 0.79–0.84 below 1.0 m versus 0.49–0.55 at 0–1.0 m. Without predefined source weights, RD-NCA ranked zone and mapped infill highest among 15 layers. Under random validation, both cellular automata reduced whole-column contamination-level error by 27% relative to the site-wide baseline. Ablation showed that site layers alone retained nearly all this gain (Figure 2c–d). Across 100 m blocks, whole-column AUC held at 0.75–0.77; on the 69-location deep subset (13/24 exceedances in one fold), rule-based CA (0.74) and random forest (0.76) extrapolated more stably than RD-NCA (0.62).

In indicative 600 mm cover scenarios (90% target recall), mean whole-column cover spanned 10.50–12.60 ha across methods (RD-NCA lowest, 10.50 ha; wide split ranges) and 13.65–15.83 ha including asbestos, whereas deep delineation below 1.0 m narrowed to 4.39–6.18 ha (Figure 3).

These findings inform a depth-specific earthwork strategy for Barking Reach. Because reworked surface fill shows unmapped scatter, 600 mm cover requires shallow verification sampling. Below 1.0 m, fill-history cellular automata guide park grading toward raised or cut-free landforms over mapped infill, retaining deeper soil in situ. Along 213 unsampled Dagenham Breach margin cells, divergent whole-column exceedance probabilities between RD-NCA and the zone baseline (0.23 versus 0.63; 0/5 exceedances, four sampled below 1.0 m; Figure 2b) prioritise deep borehole verification before fixing excavation limits.

## Keywords

Made ground; Fill history; Neural cellular automata; Brownfield remediation; Earthwork material flows

## Submission Figures

- **Figure 1.** Park exceedances by depth, mapped infill, and validation scheme. ([View clean figure](../10_训练与对比/figures/bare/fig18_depth_stratification.png))
- **Figure 2.** Whole-column exceedance probabilities, model disagreement, input ablation, and layer importance. ([View clean figure](../10_训练与对比/figures/bare/fig12_comparison.png))
- **Figure 3.** Out-of-fold 600 mm cover curves and 15-split shares at 90% target recall. ([View clean figure](../10_训练与对比/figures/bare/fig17_remediation_decision.png))

## References

- Arup (2019). *Barking Power Station: Ground Contamination Preliminary Risk Assessment and Site Investigation Scheme* (20/01094/FULL).
- Arup (2021). *Barking Power Station: Ground Contamination Risk Assessment and Initial Remediation Strategy* (21/00903/AOD).
- Arup (2022). *Barking Reach Power Station: Phase 2 Ground Contamination Risk Assessment* (21/00903/AOD).
- CL:AIRE (2014). *Development of Category 4 Screening Levels for Assessment of Land Affected by Contamination* (SP1010).
- Mordvintsev, A., Randazzo, E., Niklasson, E., & Levin, M. (2020). Growing neural cellular automata. *Distill*, 5(2), e23.
