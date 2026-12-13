# Fill History and Neural Cellular Automata: Made-Ground Contamination and Park Earthworks at Barking Reach

*DigitalFUTURES CDRF 2027 · Conference Theme: Matter Intelligence (UCL Bartlett)*  
*Formatted 4-page PDF with figures: [`CDRF2027_Abstract_Barking_Reach.pdf`](CDRF2027_Abstract_Barking_Reach.pdf)*

## Abstract

At East London's former Barking Power Station, historic reclamation and Dagenham Breach infilling left made ground up to 15 m thick, where shallow rubble, redistributed fill, hardstanding, and ashy fill overlie deeper deposits with cohesive fill generally below 1.0 m. A 2021 commercial proposal would have sealed 88% of the site, limiting 600 mm cover to 12% soft landscaping. To test how fill properties constrain earthworks without extensive hardstanding, this study adopts a hypothetical public-park scenario across 17.07 ha of soil, with 30/133 locations exceeding park criteria versus 16/133 under commercial criteria, and asks whether fill history guides excavation, retention, and cover.

This study compiled 208 made-ground sample measurements from 2020 and 2022 investigations, mapped them to 133 locations on a 5 m grid (6,843 cells), and integrated 15 archival and topographic layers (1992–2021). Public-park Category 4 Screening Level exceedances (arsenic, lead, benzo(a)pyrene) were assessed across all depths, 0–1.0 m (91 locations), and below 1.0 m (69 locations, 27 overlapping). To predict grid-wide contamination, eight-neighbour reaction-diffusion neural cellular automata (RD-NCA) were compared with 24-step source-prior diffusion cellular automata (CA), random forest, and zone baseline under repeated five-fold cross-validation (three repeats) and five-fold spatial cross-validation using 100 m blocks.

Observed data showed historical infill corresponded closely to deeper contamination but had little relation to shallow exceedances (Figure 1a–b). Below 1.0 m, 18/26 locations (69.2%) inside mapped infill exceeded park criteria versus 6/43 (14.0%) outside, compared with 1/10 (10.0%) and 9/81 (11.1%) at 0–1.0 m. Model performance reflected this split (Figure 1c): all methods performed near chance at 0–1.0 m (pooled area under the receiver operating characteristic curve, AUC 0.49–0.55), whereas random validation reached 0.79–0.84 AUC below 1.0 m and +0.27 whole-column level skill (error reduction) for both CAs. Across 100 m blocks, whole-column AUC held at 0.75–0.77, while below 1.0 m source-prior CA (0.74) and random forest (0.76) generalised more stably than RD-NCA (0.62). Permutation importance and ablation showed that RD-NCA identified zone and mapped infill without preset weights, while site layers alone matched full-model error reduction (Figure 2).

Translated into indicative 600 mm cover scenarios (90% target recall, 15 splits), whole-column RD-NCA predictions achieved 88.9% held-out recall at 10.50 ha mean cover (5.05–16.79 ha; 62,970 m³; baselines 10.91–12.60 ha), rising to 13.65 ha (85.9% recall) with trace asbestos. Below 1.0 m, mean delineated areas at 90% target recall ranged from 4.38 to 6.18 ha across methods (Figure 3).

These findings support depth-stratified earthworks at Barking Reach. Within mapped deep infill, park grading alternatives avoiding deep excavation warrant priority. Along the Dagenham Breach margin, the zone baseline and RD-NCA estimated 0.63 and 0.23 mean exceedance probabilities across 213 unsampled cells (Figure 2b), identifying a priority area for deep investigation. By contrast, surface 600 mm cover still requires shallow sampling.

## Keywords

Made ground; Fill history; Neural cellular automata; Brownfield remediation; Earthwork material flows

## Submission Figures

- **Figure 1.** Exceedances by depth, Dagenham Breach margin, infill rates, and pooled ROC-AUC. ([View clean figure](../10_训练与对比/figures/bare/fig18_depth_stratification.png))
- **Figure 2.** Site-wide exceedance probabilities, model difference, input ablation, and layer importance. ([View clean figure](../10_训练与对比/figures/bare/fig12_comparison.png))
- **Figure 3.** Out-of-fold 600 mm cover curves and 15-split cover shares at 90% target recall. ([View clean figure](../10_训练与对比/figures/bare/fig17_remediation_decision.png))

## References

- Arup (2019). *Barking Power Station: Ground Contamination Preliminary Risk Assessment and Site Investigation Scheme* (20/01094/FULL).
- Arup (2021). *Barking Power Station: Ground Contamination Risk Assessment and Initial Remediation Strategy* (21/00903/AOD).
- Arup (2022). *Barking Power Station: Phase 2 Ground Contamination Risk Assessment* (21/00903/AOD).
- CL:AIRE (2014). *Development of Category 4 Screening Levels for Assessment of Land Affected by Contamination* (SP1010).
- Mordvintsev, A., Randazzo, E., Niklasson, E., & Levin, M. (2020). Growing neural cellular automata. *Distill*, 5(2), e23.
