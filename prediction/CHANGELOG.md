# Phase 3 changelog: revision 2 against the validation review (21/30)

Every fix below is mapped to a finding in `phase3_kerala_validation_report.md`. The reviewed version is kept in `legacy/` for comparison.

| Review item | What changed | Where | Outcome |
|---|---|---|---|
| **F1** Target was pre-monsoon field water | New target: seasonal anomaly of radar water on non-permanent land, compared with the same-season median of reference years 2015–17 (each reference year is compared only with the other years). Event = +20 pp and at least 2× the median. Only **July–November** dates count. 2015 radar was added as a third reference year. | `forecast.py` (`baseline`, `EVENT`), `results/labels.csv` | No April–June positives remain. The reference years turn out to contain no window-scale flood, only 26 cell events, and the report says so. |
| **F2** No skill beyond the last radar image; forecast rain had zero weight | Basin-mean IMD rain (8 cells), a soil-wetness index (API), a routed runoff index (river proxy), bias-corrected basin GEFS rain, terrain and JRC seasonality. Every date is scored at 24, 48 and 72 h, so leads can be compared on the same dates. | `fetch_basin_rain.py`, `forecast.py` | **Not fixed in skill terms.** Forecast rain still gets about zero weight. The API gets weight once 2018 data are in. The model ties or trails continuous persistence (Brier 0.088 vs 0.080, CI −0.019 to +0.047). Reported plainly. |
| **F3** Weak baselines | Added continuous persistence (logistic on the last cell anomaly), binary persistence, per-cell climatology, a no-forecast-rain ablation, a state + terrain ablation and a 2015–17-only fit. All are compared with a paired moving-block bootstrap over dates (95% CI). | `forecast.py` (`block_bootstrap`), `results/evaluation.json` | Done. Tables in REPORT.md and index.html. |
| **F4** 16 Jul 2018 radar artefact | Radar QC: permanent-water pixels (JRC ≥ 90%) must be at least 60% dark. This fails 6 scenes, including 16 Jul 2018 (0.4% dark). Failed scenes are excluded as labels and as state. | `prepare_cells.py`, `data/radar-qc.csv` | Done. The reasons are documented in the report. |
| **F5** GEFS under-forecast not quantified | 72 h comparison for the 13 Aug run: basin 114 mm vs 315 mm observed (2.8×), point 125 vs 601 mm (4.8×). Quantile-mapping bias correction fitted on 2015–17 only, giving 161 mm after correction. | `results/gefs-bias.json`, `results/gefs-vs-imd.png` | Documented. The correction helps only a little, and the report explains why. |
| **F6** No location-based likelihood | Per-pixel radar was rebuilt for all dates (bin-identical to the original histograms). Forecasts cover 80 assessed 1 km cells, 4 cycles × 5 horizons, with maps, a GeoJSON and a spatial check against the 21 and 27 Aug radar. | `fetch_radar_grid.py`, `results/likelihood-maps.png`, `results/forecast-cells.geojson`, `results/verification-maps.png` | Done. Cell AUC is 0.88 and 0.999 on the two verified dates. |
| **F7** Smaller points | Confidence intervals on all scores. Same dates at every lead. 2019 added as an independent test year, so the evidence no longer rests on two positives from one episode. The dropped GloFAS plan is now explained (CDS needs an account and is not reachable here). | REPORT.md | Done, except a hosted repository. Pushing the package to GitHub is still up to the team. |

## Kept unchanged (the leakage controls that passed)
- No observed rain after D−2. Radar must end at least 24 h before issue.
- Thresholds, seasonal baselines and the bias correction come from the reference years only.
- GEFS is labelled as a retrospective reforecast. Valid times are exact UTC for +6/12/24/48/72 h.
- New: rolling origin. Each forecast trains only on labels whose radar ended at least 24 h before its issue time. `verify.py` checks this for every row.

## What could not be done from this environment
- **GloFAS reforecast discharge** and **ERA5-Land / SMAP soil moisture**: these need Copernicus CDS or NASA Earthdata accounts, which this environment does not have. Rainfall-derived indices stand in for them, and the report says this is a limitation.
- Everything else was re-fetched from the original public sources: Planetary Computer, IMD and NOAA S3. No values were made up or simulated.

## Disclosure
After seeing the test results, one extra predictor (rain since the last radar pass) was tried. It made no difference and was not adopted. No other choice was tuned on 2018 or 2019.
