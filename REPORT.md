# Open-data flood intelligence for Kuttanad, Kerala: final technical report

**Phases 1–4 · Event: Kerala floods, August 2018 · Study window: Kuttanad, Alappuzha district**

> **EXPERIMENTAL research output - not an official flood warning.** All forecasts are retrospective, built from the GEFSv12 reforecast.

[Dashboard](outputs/dashboard.html) · [Notebook](demo.ipynb) · [Setup (README)](README.md) · [Data access](docs/DATA_ACCESS.md) · [Detection details](detection/REPORT.md) · [Prediction details](prediction/REPORT.md)

## Summary

We built a reproducible prototype that uses only open data to do two things for one well-documented flood:

1. **Detection (observed).** Sentinel-1 radar change detection finds **20.71 km²** of potential new inundation on 21 Aug 2018 in a 97 km² window. That is 21.3% of the assessed area, with a tested sensitivity range of 16.7–22.6 km². Permanent and frequent water is separated out. Sentinel-2 agrees with the radar at F1 0.69 (P 0.81, R 0.60), measured where both sensors had clear views.
2. **Prediction (experimental).** For 80 assessed 1 km cells, the model gives the probability of radar-visible anomalous inundation at +6, +12, +24, +48 and +72 h, for 4 cycles (13, 17, 18 and 24 Aug 2018, 00 UTC). Each value has its issue time and valid time. On held-out 2018–2019 data, the model **clearly beats climatology** (Brier 0.088 vs 0.144). It **ties continuous persistence** (0.080; model minus persistence +0.009, 95% CI −0.019 to +0.047), so it shows no verified skill over the latest radar image. During the flood peak it did better than persistence: Brier 0.23 vs 0.33 on 21 Aug and 0.15 vs 0.26 on 27 Aug, with cell AUC 0.88 and 0.999 and no false alarms at p ≥ 0.5.
3. **Integration (Phase 4).** One command (`python run_demo.py`) or the notebook runs the Phase 1 data check and both tasks with their checks, then writes a catalogue of 29 observed and 20 predicted layers. Observed layers carry only an observation time. Predicted layers carry issue, valid and lead times, and the run fails its checks if any of these are inconsistent. It also writes figures and an offline dashboard that shows observed (orange) and predicted (blue) layers side by side.

The main honest finding: with the open inputs we could get, **forecast rainfall adds no measurable skill**. The radar state and terrain carry the forecast. Discharge and soil moisture are represented only by rainfall-derived proxies.

## 1. Study area and event (Phase 1)

| Item | Value |
|---|---|
| Window | 76.32–76.42° E, 9.42–9.50° N, about 97 km², at the south-east edge of Vembanad lake |
| Setting | Kuttanad: reclaimed paddy polders (padasekharams), much of it 0.6–2.2 m below mean sea level, bounded by bunds. Fed by the Pamba, Achankovil, Manimala and Meenachil rivers. Drained to the sea by Thottappally spillway and Thanneermukkom barrage |
| Event | Extreme monsoon rain on 14–17 Aug 2018 (IMD basin mean 315 mm in 72 h; 601 mm at the 9.5° N 76.75° E point), on top of a wet July, with releases from the Pamba–Kakki reservoirs. CWC recorded the Pamba peak at Malakkara as 2,900 m³/s on 16 Aug. Kuttanad was described as under water from July and fully inundated in mid to late August |
| Radar coverage | Sentinel-1 track 165 descending, about 00:41 UTC (06:11 IST), passes on 9, 21 and 27 Aug 2018. There is no pass during the 10–20 Aug peak |
| Drivers for prediction | 11 HydroBASINS level-8 units that drain to Kuttanad. Rainfall is averaged over the 8 IMD 0.25° cells inside them |

**Phase 1 package** (`phase1/`, Kerala-Phase1-v2, scored 13.5/15 after revision) holds the study decision and evidence:
- `README.md` and `index.html`: the window (about 97.6 km², 11 × 9 km) and a dated event timeline from the Kerala memorandum, the PDNA and the CWC report. Kuttanad was already flooding in July. The 10–20 Aug radar gap is stated. Kakki releases were 488, 899, 443, 356 and 309 m³/s on 15–19 Aug.
- `scenes.csv` and `footprints.geojson`: eight Copernicus Data Space Sentinel-1 products. These are the 22 Feb dry-season reference, 28 Jul, 9 Aug, 21 Aug descending and ascending, and both 27 Aug descending slices (92.55% and 7.36% of the window) plus the ascending pass. There is also one Sentinel-2B tile (43PFL, 22 Aug, 41% cloud).
- `inventory.csv`: 28 datasets with source, dates, processing, terms and limits.
- Opened samples: the full-window GLO-30 DEM (`window.asc`), a 256 × 256 VV/VH radar subset and 46 IMD values on 23 dates (`rainfall.csv`).
- `catchments.geojson`: 11 HydroBASINS level-8 units in three outlet groups (3,955, 1,319 and 544 km²).
- `forecast-selections.json`: GloFAS v4 reforecast and TIGGE requests for the 13 and 17 Aug starts. The GloFAS operational archive starts on 26 Jul 2023, so only a reforecast can cover 2018.

`phase1/verify.mjs` passes offline on Node 22. It checks the grids, rainfall, scene records, drainage groups, catalogue dates, forecast selections and every hash. The Phase 1 study polygon and DEM window are byte-identical to the copies in `detection/`.

Phase 1 left four items open:
- GloFAS and TIGGE fields were never opened.
- There was no soil-moisture sample, because SMAP and IMERG returned HTTP 401 without a login.
- TIGGE's 48 h public delay was not recorded.
- Phase 1 recommended one reporting unit for the whole window.

Phase 3 changed course on two of them. It used GEFSv12, opened message by message, in place of TIGGE. It replaced the single unit with 1 km cells, because the brief asks for location-based likelihood. GloFAS and the soil-moisture products remain out of reach (section 6).

## 2. Flood detection (Phase 2)

**Inputs.** Sentinel-1 RTC gamma0 VV/VH at 10 m (EPSG:32643) from Microsoft Planetary Computer, six descending passes (22 Feb, 30 Mar, 23 Apr, 28 Jul, 9 Aug, 21 Aug 2018) plus the 27 Aug S1B mosaic. Four Sentinel-2 L2A dates (23 Feb, 30 Mar, 24 Apr, 22 Aug). JRC GSW occurrence and GLO-30 DEM.

**Method** (`detection/detect.py`):
1. Dual-band darkness thresholds from Otsu: VV < −12.0 dB and VH < −17.1 dB.
2. A dry-season baseline: the median of 22 Feb, 30 Mar and 23 Apr.
3. *Potential inundation* = dark in both bands on 21 Aug, not dark in the baseline, and a drop of at least 3 dB in both bands. Patches smaller than the minimum size are removed.
4. *Frequent or persistent water* = dark on all four earlier dates, or JRC occurrence ≥ 90%.
5. Timing layers: change since 9 Aug, first observed in the record, and retention on 27 Aug.
6. Sentinel-2 MNDWI change on cloud-free paired pixels (SCL mask plus 3×3 erosion) as an independent-sensor check.

**Results.**

| Quantity | Value |
|---|---:|
| Assessed area | 97.13 km² |
| Potential inundation, 21 Aug | **20.71 km²** (21.3%) |
| … also changed since 9 Aug | 6.02 km² |
| … with no water signal on any earlier pass | 2.09 km² |
| … still water-like on 27 Aug | 20.12 km² |
| Frequent or persistent water | 10.14 km² |
| Sensitivity (one setting at a time) | 16.65–22.62 km² |
| Agreement with Sentinel-2 change, 91,285 paired cells | P 0.812 · R 0.601 · F1 0.691 · IoU 0.527 |

`verify.py` rebuilds the class rules, the area accounting and the agreement from the rasters, and runs synthetic cases. It passes. Phase 2 was scored 21/25.

**Limits.** The 20.71 km² mixes 2018 flood water with seasonal and managed field water, because July was already wet and the paddy calendar floods fields every year. The agreement figures compare two sensors. They do not measure accuracy against a flood map, because no independent pixel-level reference map was available. The NRSC footprint and Vishnu et al. (2019) were used only qualitatively. Wind-roughened water and flooded vegetation can be missed.

## 3. Flood likelihood to 72 hours (Phase 3, revised)

**Target.** A 1 km cell is in *anomalous inundation* when its radar water fraction on non-permanent land is at least 20 percentage points above the same-season median of the 2015–2017 reference years, and at least twice that median (or twice 2%, whichever is larger). Only July–November dates count, because in April–June field water follows the farming calendar. Of 115 cells, 80 have enough land to be assessed.

**Radar quality control.** In each scene, at least 60% of permanent-water pixels must be dark. Six of 125 scenes fail and are never used. One of them is 16 Jul 2018: only 0.4% of permanent water was dark, which points to wind-roughened water.

**Predictors** (logistic regression with non-negative slopes and a ridge penalty, refitted at every issue time):

| Predictor | Source | Time control |
|---|---|---|
| Cell and window prior anomaly | last QC-passed Sentinel-1 scene | ended ≥ 24 h before issue, ≤ 40 days old |
| Soil wetness (antecedent precipitation index, k = 0.9/day) | IMD basin rain | observations up to D−2 only |
| River proxy (routed runoff index: gamma unit hydrograph with a 48 h mean, runoff coefficient API/(API + 100 mm)) | IMD up to D−2, plus bias-corrected GEFS from issue to valid | as above |
| Forecast rain, log(1 + bias-corrected basin total) | GEFSv12 reforecast, 5 members | issue to valid |
| Low elevation, JRC seasonality | GLO-30, JRC GSW (1984–2015) | static |

**Rolling origin.** Each forecast is trained only on labels whose radar ended at least 24 h before its issue time. Thresholds, seasonal baselines and the GEFS bias correction always come from 2015–17 only. `prediction/verify.py` checks this for every row.

**Evaluation.** We held out 25 in-season QC-passed dates: 10 in 2018 and 15 in 2019, an independent year with its own August flood. Each date was scored at 24, 48 and 72 h, which gives 6,000 cell forecasts. Confidence intervals come from a paired moving-block bootstrap over dates (block of 3 dates, 4,000 resamples).

| Predictor (2018 + 2019) | Brier | AUC | Skill vs climatology | Model minus this (95% CI) |
|---|---:|---:|---:|---|
| **Multivariate model** | **0.088** | **0.904** | **+0.39** | — |
| Same, no forecast rain | 0.087 | 0.907 | +0.40 | +0.002 (−0.000 to +0.005) |
| Radar state + terrain only | 0.082 | 0.909 | +0.43 | +0.006 (−0.017 to +0.036) |
| Continuous persistence | 0.080 | 0.878 | +0.45 | +0.009 (−0.019 to +0.047) |
| Binary persistence | 0.082 | 0.787 | +0.43 | +0.006 (−0.029 to +0.049) |
| Model fitted on 2015–17 only | 0.125 | 0.904 | +0.14 | −0.037 (−0.089 to +0.000) |
| Climatology | 0.144 | 0.656 | 0 | −0.056 (−0.126 to −0.012) |

**Case forecasts (expected share of the 80 cells).**

| Issue (00 UTC) | +6 h | +12 h | +24 h | +48 h | +72 h | +72 h valid (UTC) | Persistence | Observed at +72 h |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| 13 Aug 2018 | 19.3% | 19.2% | 18.8% | 17.9% | 17.0% | 16 Aug 00:00 | 11.5% | no radar |
| 17 Aug 2018 | 22.1% | 21.9% | 21.4% | 20.3% | 19.2% | 20 Aug 00:00 | 11.5% | no radar |
| 18 Aug 2018 | 25.1% | 24.9% | 24.4% | 23.2% | 22.0% | 21 Aug 00:00 | 11.5% | 48.5% (radar 00:41) |
| 24 Aug 2018 | 51.8% | 51.0% | 49.3% | 46.8% | 44.1% | 27 Aug 00:00 | 32.5% | 69.4% (radar 00:40) |

The model under-predicted how far the flood spread, but by less than persistence did. It placed the flood well. GEFS under-forecast the 72 h basin rain for the 13 Aug run about 2.8× (114 vs 315 mm). Quantile mapping, fitted on 2015–17, raised this only to 161 mm. Phase 3 was scored 21/30 in its first version. The revised version answers every review finding (`prediction/CHANGELOG.md`).

## 4. Integrated demonstration (Phase 4)

`run_demo.py` runs six stages from `config/demo.toml`: study area, data checks (Phase 1 `verify.mjs` if Node.js is installed, then byte snapshots), detection with its verification, prediction with its verification, integration, and integrated checks. It takes about 35 s on a laptop CPU. `demo.ipynb` runs the same stages and is shipped executed. `workflow/integrate.py` adds the following:

- **Layer catalogue** (`outputs/layer_catalogue.csv`) with 29 observed layers: four detection rasters and 25 radar cell-label dates. Each has `observation_utc` only. It also lists 20 predicted layers, each with `issue_utc`, `valid_utc`, `lead_h` and the valid time in IST. Every row carries the experimental-status line.
- **Separate GeoJSONs** for observed cell labels and predicted cell probabilities, each feature tagged `layer_type`.
- **Window forecast table** (`outputs/predictions_window.csv`). For each forecast it records the latest radar and rain used, so the leakage controls can be read directly from the table.
- **Figures** 01–06 and the **offline dashboard**. The dashboard has a predicted panel with selectors for issue and lead, which shows issue, lead and valid times above the map. Beside it is an observed panel that shows the observation time and states that it is not a forecast. It also shows the forecast table, the skill chart and the limitations.
- **Integrated checks.** For every predicted layer: valid − issue = lead, the radar used is at least 24 h older than issue, and the rain used is up to D−2. Observed layers must have no forecast times, and every product must carry the label.

Reproduction status: on Python 3.13.18 (Linux) with Node 22, every Phase 2 and Phase 3 CSV and JSON result reproduces byte for byte, and all four verification scripts pass (Phase 1, Phase 2, Phase 3 and the integrated check). GeoTIFF and PNG bytes can differ by platform (README).

## 5. Uncertainty

- **Ensemble spread** (5 GEFS members) changes the expected share by less than 0.5 pp for the first three cycles, and by up to 4 pp on 24 Aug.
- **Parameter uncertainty is the dominant source.** The 10–90% range from 100 date-block refits is wide, for example 3–43% for the 21 Aug valid time, because the reference years contain no window-scale flood (only 26 cell events in 34 dates).
- **Detection sensitivity** is 16.65–22.62 km² over the tested settings. This is a range of settings, not a confidence interval.

## 6. Limitations (stated plainly)

1. **No verified skill over persistence.** The model ties the latest radar image. The 95% CI of the Brier difference spans zero in 2018, in 2019 and combined, and at every lead. Its advantage at the peak (21 and 27 Aug) rests on two cases. After the flood (Sep–Oct 2018) it did worse, because water stayed on the fields after the rain stopped.
2. **Forecast rain gets almost no weight.** Removing it changes Brier by 0.002. GEFS badly missed the extreme rain, and bias correction trained on non-flood years cannot recover it.
3. **Discharge and soil moisture are proxies.** A routed runoff index stands in for river discharge, and an antecedent-rain index for soil moisture. GloFAS reforecast, ERA5-Land and SMAP need Copernicus CDS or NASA Earthdata accounts, which this environment did not have. They are listed as future work in `docs/DATA_ACCESS.md`.
4. **The +6 h and +12 h leads are extrapolations.** No radar labels exist at those leads.
5. **The target is radar-visible anomalous water.** It is not depth, damage or official inundation. Wind, vegetation, bund breaches and gate operations still affect it. The probabilities are per 1 km cell, not areas or depths.
6. **Detection mixes seasonal or managed water with flood water.** There is no independent pixel-level reference.
7. **Small sample.** There are two flood seasons outside the reference years, and the radar gap of 10–20 Aug falls exactly on the peak.
8. **This is a retrospective reforecast.** The issue times are simulated. Real-time use would also face data latency (IMD, Sentinel-1 delivery, and the 48 h delay on public TIGGE data if TIGGE were used).

## 7. What would improve it

GloFAS reforecast discharge at the river outlets. ERA5-Land soil moisture used as reanalysis state. Tide and Thottappally/Thanneermukkom gate records. GEFS extreme-forecast indices or ensemble spread instead of member means. More flood seasons, for example 2019–2024, with Sentinel-1 and possibly NISAR. An independent reference map digitised from the NRSC footprint. The data-access page gives the steps for the account-based products.

## Sources

Copernicus Sentinel-1/2 (modified, 2015–2019) via Microsoft Planetary Computer. IMD Pune 0.25° gridded rainfall (Pai et al. 2014, *Mausam* 65:1). NOAA GEFSv12 reforecast (Hamill et al. 2022, *MWR* 150). JRC Global Surface Water (Pekel et al. 2016, *Nature* 540). Copernicus DEM GLO-30. HydroBASINS (Lehner and Grill 2013). CWC, *Study Report: Kerala Floods of August 2018* (Sep 2018). Government of Kerala, *Memorandum: Kerala floods 2018*. Vishnu et al. 2019, *Geomatics, Natural Hazards and Risk* 10:1.
