# Independent acceptance test — Kerala flood intelligence

**Score: 81/100.** The submitted Kuttanad prototype produces a reproducible historical flood map and experimental cell-level predictions. It demonstrates skill relative to climatology on a radar-derived target. It does not establish that forecast rainfall improves predictions, and a water-history input compromises the claimed historical forecast cutoff. The submission is also missing the recorded demonstration and repository link.

## Scope and scoring

Test subject: Kerala-Phase4.zip, SHA-256 `23ad5ed46e5105f1c91f30da4404845ff11005c0d86dc625dbf7c5c620674cf6`. Tests used an extracted working copy. The original submission was read only. The weights below follow the supplied evaluation image. Awarded points are independent engineering judgments.

| Rubric area | Score | Reason |
|---|---:|---|
| Phase 1 · Area and data readiness | 14/15 | Clear event, bounded study area, accessible samples, geospatial metadata and provenance. Some sources support discovery only. The inventory contains 27 data rows versus the stated 28. |
| Phase 2 · Satellite flood detection | 23/25 | Georeferenced output, verified area, dated comparisons and reproducible agreement metrics. Optical coverage and acquisition timing limit validation to a subset. |
| Phase 3 · Multivariate forecast | 22/30 | Five forecast horizons, explicit times, spatial outputs and serious baseline testing. Future information in the water-history layer weakens the historical evaluation. Short leads lack validation, and both highlighted event dates are underpredicted. |
| Phase 4 · Integrated submission | 6/10 | Integrated workflow, dashboard, notebook, figures and technical report are present. No recorded demo or repository URL was submitted. |
| Solution design and understanding | 8/10 | The design distinguishes observations from predictions and respects sensor scale. The predicted radar anomaly has a narrower interpretation than local flood likelihood, particularly in managed agricultural areas. |
| Code, documentation and reproducibility | 8/10 | Modular scripts, dependency files, offline data and usable checks. The integration command treats snapshot verification failures as nonfatal, and conflicting source dates make the provenance documentation unreliable. |
| **Total** | **81/100** | |

## Tests and findings

**Archive and input readiness.** All 321 files passed ZIP CRC testing. Independent checks matched every listed checksum: 50 Phase 1 entries, 61 detection entries and 163 prediction entries. The inventory identifies eight Sentinel-1 products. IMERG and SMAP catalogue evidence establishes discoverability only. Packaged files support an offline demo. A fresh download of every upstream product was outside this test.

**Detection.** The submitted 10 m raster opens in EPSG:32643. Independently counting 207,146 candidate pixels gives **20.7146 km²** inside the assessed window. On 91,285 paired pixels, the optical comparison gives 13,809 joint positives, 65,106 joint negatives, 3,205 SAR-only and 9,165 optical-only positives. That reproduces **F1 0.691 and IoU 0.527** across 36.514 km². The sensors observed the area about 28.5 hours apart. Cloud, sensor response, agricultural water and real flood movement can all cause disagreement. These figures measure cross-sensor agreement over their overlap. They cannot establish the accuracy of the entire map. The wet July baseline and August acquisition gap also limit attribution of newly flooded land and the local peak. The report's peak wording overstates what the imagery establishes.

**Forecast cutoff — material defect.** The prediction report describes its permanent-water history as 1984–2015. The occurrence rasters in detection and prediction are byte-identical (SHA-256 `bc523668393108fd75ab6abdaf27cbce627582ae5f146363ff58d5376997916f`). The source entry in `detection/sources.json` identifies v1.3 with coverage ending 31 December 2020. In `prediction/prepare_cells.py` occurrence affects the land mask and assessed pixels, the radar target denominator, and a model feature. The integration figure repeats the earlier end date. The static input therefore incorporates observations after the 2018 and 2019 forecast dates. Its effect on scores cannot be quantified from this submission. In contrast, independent row-level checks found zero radar or IMD observations timestamped after the corresponding issue time. Those checks establish time ordering, not real-time publication availability.

**Forecast coverage and evaluation.** The submission contains 1,600 spatial predictions: 80 distinct assessed cells × four issue cycles × five leads (6, 12, 24, 48 and 72 hours). Evaluation covers 25 radar dates × three daily leads × 80 cells. These 6,000 rows share dates, spatial conditions and observations. The 6- and 12-hour products have no direct skill estimate. Training rolls forward, so later fits can use earlier evaluation-period outcomes. This tests chronological updating. It does not constitute a frozen-model test on all of 2019.

| Method | Brier score ↓ | ROC AUC ↑ |
|---|---:|---:|
| Multivariate forecast | 0.08836 | 0.90428 |
| Continuous persistence | **0.07963** | 0.87840 |
| Model without forecast rainfall | 0.08663 | **0.90688** |
| Climatology | 0.14446 | 0.65603 |

Both metrics were independently recomputed from `prediction/results/held-out-cells.csv`. The model improves on climatology. Persistence has the best Brier score, while the full model ranks outcomes better than persistence. The submitted date-block interval for the model-minus-persistence Brier difference is −0.0193 to +0.0473. It crosses zero and does not demonstrate equivalence. Removing forecast rainfall slightly improves both point estimates. Incremental benefit from that input remains unproven.

**Event performance and interpretation.** On 21 August 2018 the probabilities sum to 17.3 expected positive cells against 38 radar positives. On 27 August they sum to 34.7 against 55. At a 0.5 threshold the forecasts miss 23 and 17 positive cells respectively with zero false alarms on these two cases. The target measures anomalous radar water fraction relative to a seasonal reference. Managed paddy water can trigger it. The historical GEFS reforecast, IMD basin rainfall, antecedent-rainfall and runoff proxies, terrain and prior satellite context constitute multivariate evidence. Gauge discharge and directly observed soil moisture are absent. Forecast and observed rainfall accumulation windows differ by approximately three hours, and correction leaves substantial rainfall underestimation in the event example. These limitations constrain physical interpretation. The evidence supports experimental anomaly probabilities; it does not establish flood depth, property damage or operational warning reliability.

**Integration and handoff.** The catalogue contains 29 observed and 20 predicted layers. All 14 notebook code cells have saved execution counts and no saved exceptions. This inspection covered saved notebook state. The dashboard's observation selector and its separately labelled 21 August extent overlay can represent different dates simultaneously. The overlay defaults on, so a viewer comparing other dates must read its label. Interactive browser behaviour was not independently verified. The submission checklist marks the demo video as still to be recorded, and the ZIP contains no video. Source files and setup instructions are present, but no hosted repository link was supplied. In `run_demo.py`, all three manifest checks allow failure and continue, so a successful top-level exit alone cannot certify original file integrity. The independently verified submitted archive passed those checks.

**End-to-end rerun.** The default run_demo.py executed on a separate copy using the packaged inputs. Detection, forecast generation and integrated checks completed. The rerun produced 29 observed and 20 predicted layers, 1,600 predicted cell rows and 2,000 observed cell rows. The time checks passed, and the rerun reproduced the reported detection counts and headline forecast scores. See the accompanying full CLI log and independent measurements.
