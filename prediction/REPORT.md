# Kuttanad · Location-based flood likelihood to 72 hours (revised)

**Phase 3 research submission, revision 2 | August 2018, Kerala, India**

[Maps, chart and tables (index.html)](index.html) · [Cell forecasts (GeoJSON)](results/forecast-cells.geojson) · [What changed and why (CHANGELOG.md)](CHANGELOG.md) · [Reproduction (README.md)](README.md)

## Summary

This revision responds to the Phase 3 validation review (21/30). Four things changed:

- **The target is now flood-like.** A 1 km cell counts as anomalous inundation when its radar water fraction on non-permanent land rises at least 20 percentage points above the same-season median of the 2015–2017 reference years, and to at least double that median. Only July–November dates are used. The April–June field water that formed all the old positives is excluded.
- **Forecasts are location-based.** Each forecast covers 80 assessed 1 km cells for 4 cycles × 5 horizons, rather than one number for the whole window.
- **More inputs and stronger checks.** The model also uses basin rainfall from 8 IMD cells, a soil-wetness index, a routed runoff index, bias-corrected GEFS forecast rain, terrain and JRC water history. The model is compared with continuous persistence and climatology, with block-bootstrap confidence intervals.
- **Bad radar scenes are removed.** A radar QC rule removes scenes where permanent water is not dark. This includes 16 July 2018.

**The headline result is mixed, and we report it as it is.** On held-out cells in the 2018 and 2019 flood seasons, the model clearly beats climatology. It also beats the same model fitted on 2015–17 only. It does **not** beat continuous persistence (the last radar image alone) by a statistically meaningful margin:

| | Model Brier | Persistence Brier | Model minus persistence (95% CI) |
|---|---:|---:|---|
| 2018 + 2019 combined | 0.088 | 0.080 | +0.009 (−0.019 to +0.047) |
| 2018 only | 0.175 | 0.146 | +0.029 (−0.047 to +0.120) |
| 2019 only | 0.031 | 0.035 | −0.005 (−0.009 to +0.002) |

Positive differences mean the model is worse. Even after basin averaging and bias correction, forecast rain still gets almost no weight, and removing it does not change skill. Observed antecedent rain (the soil-wetness index) does get weight once July 2018 is in the training data. During the event itself the model did better than persistence. For the two cycles that end at a radar pass (21 and 27 Aug), the model's cell Brier scores were 0.23 and 0.15, against 0.33 and 0.26 for persistence. After the flood it did worse: in September–October 2018 water stayed on the fields while rain stopped, and the model's rain terms pulled its probabilities down too early.

## Forecasts

All cycles start at 00 UTC. Local time is UTC + 5 h 30 min. Each entry is the area-weighted **expected share of the 80 assessed land cells in anomalous inundation**, averaged over the five GEFS members. Per-cell probabilities, member ranges and training-refit ranges are in [results/cell-forecasts.csv](results/cell-forecasts.csv) and [results/forecast-cells.geojson](results/forecast-cells.geojson). The maps are in [results/likelihood-maps.png](results/likelihood-maps.png).

| Aug 2018 start | +6 h | +12 h | +24 h | +48 h | +72 h | +72 h valid | Persistence | Observed at +72 h |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| 13 Aug | 19.3% | 19.2% | 18.8% | 17.9% | 17.0% | 16 Aug 00 UTC | 11.5% | no radar |
| 17 Aug | 22.1% | 21.9% | 21.4% | 20.3% | 19.2% | 20 Aug 00 UTC | 11.5% | no radar |
| 18 Aug | 25.1% | 24.9% | 24.4% | 23.2% | 22.0% | 21 Aug 00 UTC | 11.5% | 48.5% |
| 24 Aug | 51.8% | 51.0% | 49.3% | 46.8% | 44.1% | 27 Aug 00 UTC | 32.5% | 69.4% |

Valid times: +6 h = 06:00 UTC and +12 h = 12:00 UTC on the start day, then +24/48/72 h = 00:00 UTC on the following days. The model under-predicted the extent of the flood in both verified cycles, but less than persistence did. The spatial pattern was good: cell AUC was 0.88 on 21 Aug and 0.999 on 27 Aug. At a 0.5 cut-off there were 15 and 38 hits and no false alarms. See [results/case-verification.csv](results/case-verification.csv) and [results/verification-maps.png](results/verification-maps.png).

**Why the horizons still differ only a little, and the "wrong" way.** Probabilities fall slightly with horizon because the observed antecedent-rain index decays towards the valid time, while forecast rain adds almost nothing (F2). The 13 Aug run's GEFS rain was far too low (F5), so the later horizons could not show the rise that actually happened. The 6 h and 12 h horizons are still extrapolations: there are no radar labels at those lead times.

## Inputs and provenance

| Input | Coverage and processing | Use |
|---|---|---|
| Sentinel-1 RTC VV/VH (Planetary Computer) | Track 165 descending, **125 dates, 2015–2019**. Rebuilt per pixel on the Phase 2 10 m grid with the original method: slice merging, complete 5×5 linear boxcar, 0.25 dB bins. **All 78 original dates reproduce the archived histograms bin-for-bin.** Water = VV < −15 dB and VH < −22 dB (unchanged). Shipped as packed masks in `data/radar-grid/`. | Cell and window state (prior anomaly), labels, QC |
| JRC Global Surface Water occurrence 1984–2015 | From Phase 2, on the same grid. Occurrence ≥ 90% = permanent water. All of it predates the study years. | Permanent-water mask, radar QC, per-cell seasonality |
| Copernicus GLO-30 DEM | From Phase 2, on the same grid. | Per-cell median elevation |
| IMD 0.25° gauge rainfall | 2015–2019. **Basin mean of the 8 grid cells inside the 11 HydroBASINS units** that drain to Kuttanad, plus the two original cells. These reproduce the archived `imd.csv` exactly. Date D covers 03 UTC D−1 to 03 UTC D, which was checked against GEFS in 2016–17 (correlation 0.76 for this alignment, against 0.54 and 0.37 for the others). | Soil-wetness index (API), routed runoff index |
| NOAA GEFSv12 reforecast APCP | 0.25°, the same 8 basin cells and the original point. Fetched per GRIB message by byte range. Initialisations at label −1, −2 and −3 days (control), plus the four case cycles × 5 members. Issue, step, unit and grid are checked for every message. | Forecast basin rain, bias-corrected |
| HydroBASINS L8, CWC report | Basin mask for rainfall. CWC is used for context only. | — |

GEFSv12 is a **retrospective reforecast**. The "issue" times are simulated forecast origins, not what a forecaster could have issued in 2018. GloFAS reforecast discharge and soil-moisture products (ERA5-Land, SMAP) **could not be fetched from this environment**, because the Copernicus CDS and NASA Earthdata need accounts or hosts that are not allowed. Neither is used. Discharge and soil moisture are represented by the two rainfall-derived indices below. That is a limitation, not a substitute for the real products.

## Target, model and time controls

1. **Radar QC (F4).** For each scene, the share of permanent-water pixels classified dark must be at least 60%. In 2016–17 the values cluster at 72–94%, apart from two clear outliers. The rule fails 6 of 125 scenes: 27 Jun 2017, 19 Sep 2017, 29 May 2018, 10 Jun 2018, **16 Jul 2018** and 21 Oct 2019. On 16 Jul 2018 only **0.4%** of permanent water was dark (median VV of the window −8.75 dB). That points to wind-roughened water during a period the Kerala memorandum describes as flooded. Failed scenes are never used as labels or as prior state. The forecast falls back to the last scene that passed.
2. **Seasonal anomaly target (F1).** For each cell, compare the dark fraction on non-permanent land with the median of the reference-year scenes within ±31 days of the same day of year. The window widens to ±45 or ±60 days if fewer than 2 scenes are found. Reference years are 2015–2017. A reference-year label uses only the *other* reference years, so it is not compared with itself. Event = anomaly ≥ 20 pp **and** fraction ≥ 2 × max(median, 2%). Only **July–November** label dates count. Over April–June, field water from the paddy calendar recurs each year (and in 2015–17 its timing shifted by weeks), so a seasonal anomaly there still mostly measures farming. The reference years 2015–17 contain **no window-scale flood**. They have only 26 cell-level events across 34 dates. This is the fundamental data limitation: a model fitted on these years alone cannot learn the flood response.
3. **Rolling origin.** Each forecast is fitted on every in-season label whose radar ended at least 24 h before its issue time. The reference years are always included, plus any earlier 2018/2019 labels. Thresholds and seasonal baselines always come from the reference years only. A 2015–17-only fit is reported alongside.
4. **Predictors (all non-negative slopes, ridge penalty, standardised within each fit):**
   - the cell's prior anomaly and the window's prior anomaly, from the last QC-passed scene ending at least 24 h before issue and at most 40 days old;
   - **soil wetness**: an antecedent precipitation index (k = 0.9/day) of basin IMD rain up to D−2, aged to the valid time;
   - **river proxy**: a routed runoff index. Basin rain pulses (IMD to D−2, plus bias-corrected GEFS from issue to valid) pass through a gamma unit hydrograph (mean 48 h) with a runoff coefficient API/(API + 100 mm);
   - **forecast rain**: log(1 + bias-corrected basin GEFS total from issue to valid);
   - **terrain and land surface**: the cell's negative median elevation and its mean JRC occurrence.

   The memory, unit-hydrograph and runoff constants were set beforehand and not tuned. One extra predictor (rain since the last radar pass) was tried *after* seeing results. It changed Brier by less than 0.001 and was not adopted.
5. **Leakage controls kept.** No observed rain after D−2. Radar ends at least 24 h before issue. Thresholds, baselines and the GEFS bias correction come from 2015–17 only. GEFS is labelled as a reforecast. `verify.py` checks every row for these rules and for the rolling-origin cutoffs.

## GEFS under-forecast and bias handling (F5)

For the 13 Aug 00 UTC run, over the same 72 h window (IMD dates 14–16 Aug):

| Series | 72 h rain |
|---|---:|
| IMD observed, point 9.5° N 76.75° E | **601 mm** |
| GEFS control, point | 125 mm |
| IMD observed, basin mean | **315 mm** |
| GEFS control, basin mean | 114 mm (members 74–129 mm) |
| GEFS control, basin mean, bias-corrected | 161 mm |

GEFS under-forecast basin rain by about **2.8×** and point rain by about **4.8×**. The bias correction is a quantile mapping of daily basin totals, GEFS to IMD, fitted on 372 day-pairs from 2015–17 only (daily correlation 0.73). Above the top reference quantile it applies a fixed ratio (1.53). It raises the event total from 114 to 161 mm, which is still about half of what was observed. No correction trained on non-flood years can recover an extreme the model did not forecast. This caps what any rain-driven forecast could achieve from this input, and it is a main reason forecast rain carries no weight. A useful next step would be to test GEFS ensemble spread or extreme-forecast indices rather than member means.

## Evaluation

**Design.** The held-out data are 25 in-season QC-passed radar dates: 10 in 2018 and 15 in 2019, the latter an independent year with its own August flood. Every date is scored at **24, 48 and 72 h** from three separate issue times, so all three leads use the same dates. That gives 25 × 3 × 80 = 6,000 cell forecasts. Brier score, AUC and Brier skill against climatology are reported. Significance comes from a **paired moving-block bootstrap over dates** (block = 3 dates, 4,000 resamples). It respects the strong correlation between cells on the same date and between neighbouring dates.

| Predictor (2018 + 2019) | Brier | AUC | Skill vs climatology | Model minus this (95% CI) |
|---|---:|---:|---:|---|
| **Multivariate model (rolling origin)** | **0.088** | **0.904** | **+0.39** | — |
| Same model, no forecast rain | 0.087 | 0.907 | +0.40 | +0.002 (−0.000 to +0.005) |
| Radar state + terrain only | 0.082 | 0.909 | +0.43 | +0.006 (−0.017 to +0.036) |
| Continuous persistence (logistic on last cell anomaly) | 0.080 | 0.878 | +0.45 | +0.009 (−0.019 to +0.047) |
| Binary persistence | 0.082 | 0.787 | +0.43 | +0.006 (−0.029 to +0.049) |
| Multivariate model, 2015–17 fit only | 0.125 | 0.904 | +0.14 | −0.037 (−0.089 to +0.000) |
| Climatology (cell event rate, smoothed) | 0.144 | 0.656 | 0 | **−0.056 (−0.126 to −0.012)** |

By lead, model Brier is 0.088 / 0.088 / 0.089 at 24/48/72 h and persistence is 0.080 at every lead. No lead shows a significant difference. Window-level expected share has a mean absolute error of 0.092 for the model and 0.083 for persistence. The conclusions do not change if the cell threshold is moved to 15 pp or 25 pp: the model beats climatology, roughly ties persistence, and stays a little behind it.

**How to read this.**
1. The new target and the location-based maps are sound. Discrimination between cells is good (AUC 0.90 overall), largely because of the radar state and terrain.
2. The rain, soil and river inputs do **not** add verifiable skill over the latest radar image in this record. The record has only two flood seasons outside the reference years, and its forecast rain badly missed the extreme.
3. Training on 2015–17 alone is clearly worse in 2018 (Brier 0.272 against 0.175). Updating the model as each new radar label arrives matters, because the reference years had no floods.
4. With 10 + 15 dates, the confidence intervals are wide. Several differences that look large in 2018 are not significant.

## Uncertainty and limitations

- **Spread.** GEFS member spread changes the expected share by less than 0.5 pp for the first three cycles and by up to 4 pp on 24 Aug. Training-refit spread (100 date-block bootstrap refits) is large, for example 3–43% for 21 Aug. Parameter uncertainty dominates, as expected with so few flood labels.
- **Target validity.** The target is radar-visible anomalous water, not depth or damage. Wind, vegetation and gate operations still affect it. QC removes the worst wind cases but not partial ones.
- **Inputs not available here.** GloFAS discharge, satellite soil moisture, tide, bund and gate operations, and reservoir releases. CWC data are used as context only.
- **Extent and depth.** The probabilities are per 1 km cell. They are not inundated area or water depth, and no stage or hydraulic data exist to convert them.
- **Use.** These are experimental retrospective estimates for reviewing method behaviour. They are not warnings.
