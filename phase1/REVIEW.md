# Response to the Phase 1 review

The original submission is preserved separately. This revision does not assign itself a score.

| Finding | Change and evidence | Remaining limit |
|---|---|---|
| Discharge | Aligned the two proposed starts with GloFAS v4 reforecasts. forecast-selections.json contains four selections and the exact matching provider constraints. The operational archive gap is explicit. | No as-issued 2018 discharge run. Account-based retrieval and reach checks remain open. |
| Scale | Added actual HydroBASINS polygons, outlet IDs, aggregation rules and one window-level reporting unit. | Confirm river names, diversions and gauges before treating divides as physical controls. |
| Scenes | Added February, the 21 August ascending pass, both 27 August descending slices and a further ascending pass. scenes.csv gives coverage and CDSE links. The missing peak interval is explicit. | Only the main 21 August pass was sampled. Check the seam, baseline wetness and local optical cloud. |
| Indian evidence | Opened IMD rainfall, transcribed CWC measurements, documented outlet controls and linked two regional reference maps. | Gate logs and independent date-matched pixel labels remain missing. |
| Sample evidence | Opened two real radar bands, the full-window DEM and 23 days of IMD rain. Checked every expected NASA timestamp and both forecast catalogues. | NASA returned HTTP 401. IMERG and SMAP pixel values and flags remain unchecked. TIGGE and GloFAS fields were not downloaded. IMD is a separate observation source. |
| Land cover | Added Dynamic World for 2018 and retained MODIS as fallback. | Local cloud-free coverage and confidence remain untested. |
| Reproduction | Added pinned dependencies, lockfile, scripts, offline checks, CDSE-first access, DEM cautions and a local Git checkpoint. | The source and setup instructions are available in the [project repository](https://github.com/Dinesh-2108/kuttanad-flood-intel). |

## Other reference leads

The [23 August NRSC sheet](https://ndem.nrsc.gov.in/documents/Disaster_Document/2018/KL/klflood50dsc23082018_1/klflood50dsc23082018_map_1.pdf) concerns Ezhumanthuruthu north of the window. Do not assume local coverage. [Charter activation 582](https://disasterscharter.org/ru/web/guest/activations/-/article/flood-in-india-activation-582-) is a discovery lead whose individual maps need footprint, time and sensor checks. The supplied [DFO 4663 address](https://floodobservatory.colorado.edu/Events/4663/2018India4663.html) returned HTTP 404 during this review. Neither lead was counted as verified ground truth.

## Acceptance checks

Use RUN.md to repeat the checks. Review the three sample types in index.html and QGIS. Confirm the time gap, inspect the two partial footprints, distinguish the 2025 reference dates from the 2018 valid periods and review the evidence column in inventory.csv. The remaining account-restricted checks are documented separately from completed work.
