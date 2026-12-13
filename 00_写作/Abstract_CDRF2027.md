# Fill History and Neural Cellular Automata: Made-Ground Contamination and Park Earthworks at Barking Reach

*DigitalFUTURES CDRF 2027 · Conference Theme: Matter Intelligence (UCL Bartlett)*  
*Formatted 4-page PDF with figures: [`CDRF2027_Abstract_Barking_Reach.pdf`](CDRF2027_Abstract_Barking_Reach.pdf)*

## Abstract

At East London's former Barking Power Station, historic reclamation and Dagenham Breach infilling left up to 15 m of made ground, where shallow rubble, redistributed fill, hardstanding, and ashy fill overlie deeper deposits with cohesive fill generally below 1.0 m. A 2021 commercial proposal would have sealed 88% of the site, limiting 600 mm cover to 12% soft landscaping. To examine earthworks without extensive hardstanding, this study models a hypothetical public park across 17.07 ha of soil (30/133 park exceedances versus 16/133 commercial), asking whether fill history guides excavation, retention, and cover.

This study compiled 208 made-ground sample measurements (2020 and 2022), mapped them to 133 locations on a 5 m grid (6,843 cells), and integrated 15 archival and topographic layers (1992–2021). Public-park Category 4 Screening Level exceedances (arsenic, lead, benzo(a)pyrene) were assessed across all depths, 0–1.0 m (91 locations), and below 1.0 m (69 locations, 27 overlapping). To predict grid-wide contamination, an eight-neighbour reaction-diffusion neural cellular automaton (RD-NCA) was compared with a 24-step source-prior rule-based cellular automaton (CA), random forest, and zone baseline under five-fold cross-validation repeated three times and five-fold 100 m spatial-block validation.

Depth stratification separated two material regimes (Figure 1a–b): below 1.0 m, 18/26 locations (69.2%) inside mapped infill exceeded park criteria versus 6/43 (14.0%) outside, whereas reworked 0–1.0 m fill showed unmapped scatter at 1/10 (10.0%) and 9/81 (11.1%). Model performance confirmed this split (Figure 1c). Under random validation, models reached 0.79–0.84 pooled area under the receiver operating characteristic curve (AUC) below 1.0 m (versus 0.49–0.55 at 0–1.0 m). Without preset weights, RD-NCA isolated zone and mapped infill from the 15 layers, matched expert rule-based CA in whole-column contamination-level error reduction (27%; outperforming random forest in 13/15 splits), and confirmed via ablation that archival layers govern site-wide accuracy (Figure 2). Across 100 m blocks, whole-column AUC held at 0.75–0.77; on the 69-location deep subset (13/24 exceedances in one fold), compact rule-based CA (0.74) and random forest (0.76) extrapolated more stably than RD-NCA (0.62).

Translated into indicative 600 mm cover scenarios (90% target recall, 15 splits), whole-column RD-NCA achieved 88.9% held-out recall at 10.50 ha mean cover (5.06–16.79 ha; 62,970 m³; other methods 10.91–12.60 ha), and 13.65 ha (85.9% recall, versus 14.50–15.83 ha) when asbestos detection was included. Below 1.0 m, 90%-target mean delineated areas ranged from 4.39 to 6.18 ha across methods (Figure 3).

These findings establish a two-tier earthwork strategy for Barking Reach. While shallow fill requires surface sampling to allocate 600 mm cover, fill-history cellular automata guide deeper park grading: avoiding deep cuts within mapped infill (4.39–6.18 ha) and targeting deep verification along 213 unsampled Dagenham Breach margin cells, where RD-NCA diverges most from the zone baseline (0.23 versus 0.63; 0/5 exceedances, four sampled below 1.0 m; Figure 2b), before fixing excavation limits.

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
