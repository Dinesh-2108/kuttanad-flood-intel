# Phase 3 (revised) · Kuttanad location-based flood likelihood

Open **index.html** for the maps, charts and tables. It works offline. **REPORT.md** has the method, results and limitations. **CHANGELOG.md** maps each change to the validation review.

## Files

| File | Purpose |
|---|---|
| results/cell-forecasts.csv | 1,600 rows: 4 cycles × 5 horizons × 80 cells. Issue and valid UTC, member mean/min/max, refit p10/p90, persistence and climatology, and the radar match where one exists |
| results/forecast-cells.geojson | The same rows as 1 km cell polygons (WGS 84). In QGIS, filter by `issue_utc` and `lead_h` and colour by `p_mean` |
| results/forecasts.csv | 20 window summaries: expected share of cells, ranges, persistence, GEFS rain raw and bias-corrected |
| results/likelihood-maps.png, verification-maps.png, forecast-chart.png, gefs-vs-imd.png | Figures |
| results/held-out-cells.csv, held-out-window.csv, evaluation.json | Held-out 2018/2019 evaluation, all predictors, bootstrap CIs, coefficients |
| results/labels.csv, case-verification.csv, gefs-bias.json | Labels and QC per radar date, spatial checks, GEFS bias and event diagnosis |
| data/radar-grid/ | Packed per-pixel water and valid masks, 125 Sentinel-1 dates, 2015–2019 |
| data/cell-fractions.csv, cells.geojson, radar-qc.csv | Cell tables, cell geometry with static attributes, scene QC |
| data/imd-basin.csv, gefs-basin.csv | Basin-mean and point rainfall. The GEFS rows carry their source URL and byte range |
| data/occurrence.tif, elevation.tif, area.tif | JRC GSW occurrence, GLO-30 DEM and study mask on the Phase 2 grid |
| legacy/ | The reviewed version's scripts, results and report, plus the original histogram and rain inputs |

## Run from the included data

```bash
python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
.venv/bin/python verify.py --snapshot     # check the delivered bytes first
.venv/bin/python prepare_cells.py         # masks -> cell tables and QC
.venv/bin/python forecast.py              # about 20 s
.venv/bin/python present.py
.venv/bin/python verify.py
```

On Windows use `.venv\Scripts\python.exe`. This was tested with Python 3.13 on Linux. Numeric results should match to floating-point precision. PNG bytes can differ between platforms.

## Rebuild from public sources (optional)

`fetch_radar_grid.py` needs planetarycomputer.microsoft.com and sentinel1euwestrtc.blob.core.windows.net. It rebuilds per-pixel masks with the same method as the original `radar.mjs`. The 78 original dates match the archived histograms bin-for-bin. `fetch_basin_rain.py imd gefs` needs imdpune.gov.in and noaa-gefs-retrospective.s3.amazonaws.com. No accounts are needed. Both scripts cache under `cache/`.

## Credits

Contains modified Copernicus Sentinel data 2015–2019, processed by Microsoft Planetary Computer (Sentinel-1 RTC). Rainfall: IMD Pune gridded rainfall (Pai et al. 2014). Forecast rain: NOAA/NCEP GEFSv12 reforecast (AWS Open Data). Water history: EC JRC Global Surface Water (Pekel et al. 2016). Terrain: Copernicus GLO-30 DEM. Basins: WWF HydroSHEDS HydroBASINS (Lehner and Grill 2013). Event context: CWC Kerala flood study (2018). Check each provider's terms before redistributing extracts.
