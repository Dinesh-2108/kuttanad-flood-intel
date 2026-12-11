# Kuttanad flood intelligence

Kuttanad floods almost every year, and much of its farmland lies below sea level.<br>
This prototype is for disaster management officials in Alappuzha district, Kerala.<br>
It maps floodwater seen by satellite and estimates where flooding may occur up to 72 hours later.<br>
On 21 August 2018, radar mapped **20.7 km² of potential new inundation**. A second satellite showed partial agreement.<br>
![Satellite map of potential inundation in the Kuttanad study window on 21 August 2018](https://dinesh-2108.github.io/kuttanad-flood-intel/outputs/observed_flood_extent_wgs84.png)

[Open the full-size flood map](https://dinesh-2108.github.io/kuttanad-flood-intel/outputs/observed_flood_extent_wgs84.png)

[Open the dashboard on GitHub Pages](https://dinesh-2108.github.io/kuttanad-flood-intel/outputs/dashboard.html)

## What the August floods showed

Where both satellites had usable observations, Sentinel-1 radar and Sentinel-2 optical imagery agreed on enough newly flooded pixels for an F1 score of 0.69. They observed the area about 28 hours apart.

On two flood-event dates, the 72-hour model beat a baseline based on the last radar observation. Brier scores were **0.23 versus 0.33** on 21 August and **0.15 versus 0.26** on 27 August (lower is better). Both forecasts underestimated the number of affected cells. Across the full evaluation, persistence scored better overall, **0.080 versus 0.088** for the model. Removing forecast rainfall slightly improved the model's score. Local river flow and tide measurements are candidates to test next.

These experimental estimates use retrospective weather forecasts. The water-history layer includes observations through 2020, which limits how the historical scores can be interpreted. Official flood warnings come from the responsible authorities.

| | |
|---|---|
| Final technical report | [REPORT.md](REPORT.md) |
| Interactive demo (offline) | [outputs/dashboard.html](outputs/dashboard.html) |
| Notebook walk-through (executed) | [demo.ipynb](demo.ipynb) |
| Getting the open datasets | [docs/DATA_ACCESS.md](docs/DATA_ACCESS.md) |

## Quick start (about 1 minute on a laptop CPU)

Needs Python 3.12 or 3.13 with pip. Node.js 22–24 is optional and is used only for the Phase 1 check. All the prepared inputs are in the repository, so no account or internet access is needed after installing packages.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt     # Windows: .venv\Scripts\python.exe
.venv/bin/python run_demo.py                             # full run, config/demo.toml
```

Then open `outputs/dashboard.html` in any browser.

What the run prints, stage by stage:

| Stage | What it does | Time |
|---|---|---|
| `[1] STUDY AREA` | Window 76.32–76.42° E, 9.42–9.50° N (~97 km²); 80 assessed 1 km forecast cells | instant |
| `[2] DATA CHECKS` | Phase 1 `verify.mjs` (study area, scenes, IMD sample, catchments, forecast selections, hashes; runs only if Node.js 22–24 is installed), then compares the delivered files with `SHA256SUMS` in `detection/` and `prediction/` | 1 s |
| `[3] FLOOD DETECTION · OBSERVED` | Phase 2: Sentinel-1 change detection for 21 Aug 2018, Sentinel-2 cross-check, then `verify.py` | 5 s |
| `[4] FLOOD LIKELIHOOD · PREDICTED` | Phase 3: radar QC and cell tables, rolling-origin model, maps, then `verify.py` | 25 s |
| `[5] INTEGRATION` | Phase 4: layer catalogue, observed vs predicted figures, dashboard | 5 s |
| `[6] INTEGRATED CHECKS` | Issue, valid and lead times consistent; observed layers carry no forecast times; every product carries the experimental label | instant |

Run one stage with `--stage area|snapshot|detect|predict|integrate|check`. A full run writes its log to `outputs/run_log.txt`. A single-stage run writes `outputs/run_log_<stage>.txt`.

**Notebook.** `pip install -r requirements-notebook.txt`, then open `demo.ipynb` in JupyterLab, or execute it headless:

```bash
.venv/bin/python -m jupyter execute demo.ipynb --inplace
```

## Configuration

`config/demo.toml` (default) re-runs everything. `config/quick.toml` only integrates the shipped Phase 2 and 3 results.

```toml
[paths]
phase1     = "phase1"        # Phase 1 package
detection  = "detection"     # Phase 2 package
prediction = "prediction"    # Phase 3 package
outputs    = "outputs"

[run]
snapshot_check = true        # byte check before regenerating
detect         = true        # re-run detection
predict        = true        # re-run prediction

[demo]
highlight_issue_utc = "2018-08-24T00:00:00Z"   # 2018-08-13 | 08-17 | 08-18 | 08-24, all 00 UTC
highlight_lead_h    = 72                       # 6 | 12 | 24 | 48 | 72
probability_cutoff  = 0.5
label = "EXPERIMENTAL research output - not an official flood warning"
```

```bash
.venv/bin/python run_demo.py --config config/quick.toml
```

The dashboard also opens on a given cycle from the URL, for example `dashboard.html#2018-08-18T00:00:00Z|72`.

## How observed and predicted layers are kept apart

| | OBSERVED | PREDICTED (experimental) |
|---|---|---|
| Colour | orange | blue |
| Time fields | `observation_utc` only (satellite acquisition) | `issue_utc`, `valid_utc`, `lead_h` (and IST equivalents) |
| Sources | Sentinel-1 RTC, Sentinel-2 L2A, radar cell labels | rolling-origin model fed by radar state ≥ 24 h before issue, IMD rain to D−2, GEFSv12 reforecast |
| Files | `detection/results/*.tif`, `outputs/observed_cells.geojson` | `outputs/predicted_cells.geojson`, `outputs/predictions_window.csv` |

`outputs/layer_catalogue.csv` lists all 49 layers (29 observed, 20 predicted) with these fields. `run_demo.py --stage check` fails if any predicted layer has `valid − issue ≠ lead`, uses radar newer than issue − 24 h or rain after D−2, or if any observed layer carries a forecast time. Local time is UTC + 5 h 30 min.

## Outputs

| File | Content |
|---|---|
| `outputs/dashboard.html` | Single offline page: study area, inputs timeline, steps and run log, side-by-side observed/predicted explorer, forecast table, skill and limits |
| `outputs/predictions_window.csv` | 20 forecasts (4 cycles × 5 leads): issue/valid in UTC and IST, latest radar and rain used, expected share of cells, member range, refit p10–p90, persistence, observation at valid time |
| `outputs/predicted_cells.geojson` | 1,600 cell forecasts (WGS 84). In QGIS filter on `issue_utc` and `lead_h`, colour by `p_mean` |
| `outputs/observed_cells.geojson` | 2,000 observed radar cell labels (25 in-season dates, 2018–19) |
| `outputs/layer_catalogue.csv` | Every layer with type, times, file and source |
| `outputs/figures/01–06*.png` | Study area, inputs timeline, observed layers, predicted layers, predicted vs observed, skill |
| `outputs/observed_*_wgs84.png` | Detection classes reprojected to WGS 84 for overlays |
| `outputs/run_summary.json`, `run_log.txt` | Machine-readable summary and the last execution log |
| `phase1/` | Phase 1 evidence: `index.html` (offline preview), `inventory.csv` (28 inventory rows), `scenes.csv`, `REVIEW.md`, `RUN.md`, samples (`window.asc`, `vv/vh.asc`, `rainfall.csv`) |
| `detection/results/` | Phase 2 GeoTIFFs (EPSG:32643, 10 m): `flood-extent.tif`, `potential-inundation.tif`, `follow-up.tif`, optical comparison, `summary.json` |
| `prediction/results/` | Phase 3 tables, evaluation with bootstrap CIs, GEFS bias, case verification |

## Repository layout

```
run_demo.py            one-command workflow (stages above)
workflow/integrate.py  Phase 4 integration, figures, dashboard, checks
config/                demo.toml, quick.toml
demo.ipynb             executed notebook version of the workflow
phase1/                Phase 1 package (Kerala-Phase1-v2): study area, event timeline, scene table, data inventory, samples, verify.mjs
detection/             Phase 2 package (detect.py, verify.py, figures.py, prepare.py, download.mjs, inputs/, results/)
prediction/            Phase 3 package (prepare_cells.py, forecast.py, present.py, verify.py, fetch_*.py, data/, results/)
outputs/               Phase 4 products (regenerated on each run)
docs/                  data access, screenshots
REPORT.md              final technical report (Phases 1–4)
```

Each phase includes its own documentation and file checksums.

## Reproducibility notes

- Tested with Python 3.13.18 on Linux. Phase 2 was first tested on Windows with Python 3.12.10. Numeric results (CSV, JSON, raster values) reproduce exactly. PNG and GeoTIFF bytes can differ between platforms and library builds.
- After any re-run, the detection snapshot check reports a byte mismatch for regenerated GeoTIFFs and PNGs. This is expected. `verify.py` (without `--snapshot`) then checks values and rules, and it must pass.
- The detection and prediction scripts overwrite their own `results/`. Work on a copy for experiments.
- `requirements-lock.txt` is a full `pip freeze` of the tested environment.

## Rebuilding the inputs from public sources

This is optional. The repository already ships the prepared subsets. See [docs/DATA_ACCESS.md](docs/DATA_ACCESS.md) for every dataset, its URL, whether it needs an account, and the exact commands:

```bash
pip install -r requirements-rebuild.txt
cd detection && npm ci --ignore-scripts && node download.mjs && python prepare.py      # Sentinel-1/2 subsets
cd ../prediction && python fetch_radar_grid.py && python fetch_basin_rain.py imd gefs   # 125 radar dates, IMD, GEFS
```

## Credits and terms

Contains modified Copernicus Sentinel data 2015–2019, processed by Microsoft Planetary Computer (Sentinel-1 RTC, Sentinel-2 L2A). Rainfall: IMD Pune 0.25° gridded rainfall (Pai et al. 2014). Forecast rain: NOAA/NCEP GEFSv12 reforecast (NOAA Open Data Dissemination on AWS). Water history: EC JRC Global Surface Water v1.3 (Pekel et al. 2016). Terrain: Copernicus DEM GLO-30, © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA. Basins: WWF HydroSHEDS HydroBASINS (Lehner and Grill 2013). Event context: CWC *Study Report: Kerala Floods of August 2018*. Check each provider's terms before redistributing extracts. Project code is available under the [MIT License](LICENSE). Third-party data retain their provider terms.

