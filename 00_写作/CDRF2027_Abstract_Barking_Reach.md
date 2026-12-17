# Material-Informed Computational Design of Park Earthworks: Made-Ground Stratigraphy and Fill History at Barking Reach

## Abstract

In brownfield park design, grading determines which made-ground layers are excavated, exposed, or retained in situ. Combining measurements across depths can obscure differences between surface fill and deeper material exposed during excavation. At East London's former Barking Power Station, reclamation and Dagenham Breach infilling left up to 15 m of made ground, where reworked rubble, hardstanding, and ashy fill overlie cohesive fill generally below 1.0 m (Arup, 2019, 2021). Whereas a 2021 commercial scheme would have sealed 88% of the site, this study examines a 17.07 ha unsealed park to ask how depth-specific material information and fill history inform grading and clean-cover decisions.

Two site investigations (Arup, 2021, 2022) yielded 208 made-ground samples at 133 locations; arsenic, lead, and benzo(a)pyrene were assessed against public-park Category 4 Screening Levels (CL:AIRE, 2014). Screening results were divided at 1.0 m and mapped onto a 5 m grid with 15 archival and topographic layers, where 98% of cells lacked samples. Neural cellular automata learn local rules (Mordvintsev et al., 2020) and have been reported to complete spatial maps from local observations (Butler et al., 2026). A reaction-diffusion neural cellular automaton (RD-NCA) was therefore trained per depth interval over three repeats of five-fold cross-validation (15 splits) to estimate exceedance probabilities.

Below 1.0 m, 69.2% of sampled locations inside mapped historical infill (18/26) exceeded park criteria versus 14.0% outside it (6/43); in the reworked upper metre, rates were 10.0% and 11.1% (Figure 1). In unsampled Dagenham Breach cells, RD-NCA estimated mean deep exceedance probabilities of 0.62 inside mapped infill and 0.23 across 213 margin cells outside it, versus 0.11 for shallow fill (Figure 2a–b). Across all depths, site layers alone reduced contamination-level prediction error by 27% relative to the site mean, versus 11% for measurements alone. Site zone and mapped historical infill had the highest permutation importance (Figure 2c–d).

Screening thresholds were calibrated on held-out folds for 90% exceedance recall. Assuming 600 mm cover, covering all 17.07 ha would require 102,420 m³ of clean soil (Figure 3). Over 15 splits, mean cover was 62,970 m³ (10.50 ha) across all depths, versus 85,961 m³ (14.33 ha) for the upper metre alone, where scattered exceedances did not follow archival boundaries. Screening below 1.0 m identified 5.64 ha on average for pre-excavation assessment.

These findings support distinct earthwork strategies below and above 1.0 m. Over mapped historical infill, designers can retain deeper fill in situ by maintaining or raising ground levels and siting swales, tree pits, and utilities in lower-risk areas verified locally. Along the 0.53 ha Dagenham Breach margin, targeted boreholes can clarify infill limits before excavation. In the upper metre, dispersed exceedances make local sampling necessary to define clean-cover extent. Depth-specific material information and fill history thus guide both landform grading and imported clean-soil allocation in computational design.

## Keywords

Material-informed design; Made ground; Fill history; Park earthworks; Neural cellular automata

## Figures

**Figure 1.** Public-park exceedances by depth and mapped infill, with lead profiles.

**Figure 2.** RD-NCA exceedance probability, Dagenham Breach detail, and input evaluation.

**Figure 3.** Clean-cover volumes by depth and section A–A′ across mapped infill.

## References

Arup (2019). *Barking Power Station: Ground Contamination Preliminary Risk Assessment and Site Investigation Scheme* (20/01094/FULL).

Arup (2021). *Barking Power Station: Ground Contamination Risk Assessment and Initial Remediation Strategy* (21/00903/AOD).

Arup (2022). *Barking Reach Power Station: Phase 2 Ground Contamination Risk Assessment* (21/00903/AOD).

Butler, J., Lee, C., & Lawry, J. (2026). Emergent spatial map completion in neural cellular automata. *Artificial Life Conference Proceedings*, 38, Article 30.

CL:AIRE (2014). *Development of Category 4 Screening Levels for Assessment of Land Affected by Contamination* (SP1010).

Mordvintsev, A., Randazzo, E., Niklasson, E., & Levin, M. (2020). Growing neural cellular automata. *Distill*, 5(2), e23.
