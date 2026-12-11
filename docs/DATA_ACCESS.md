# Obtaining the open datasets

The repository already contains every prepared input, so `run_demo.py` works offline. This page explains where each input comes from and how to fetch it again. All the sources used are free. Only the two marked *account* were **not** used, because they need a login.

| Dataset | Used for | Access | Account | Rebuild command | Lands in |
|---|---|---|---|---|---|
| Sentinel-1 RTC (VV/VH, IW, track 165 descending), Microsoft Planetary Computer | Detection (6 dates + 27 Aug 2018 mosaic); prediction state and labels (125 dates 2015–2019) | STAC API `https://planetarycomputer.microsoft.com/api/stac/v1`, collection `sentinel-1-rtc`. Short-lived SAS tokens are requested automatically from `https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-1-rtc`. COGs are read by HTTP range from `sentinel1euwestrtc.blob.core.windows.net` | No | `cd detection && npm ci --ignore-scripts && node download.mjs && python prepare.py`; `cd prediction && python fetch_radar_grid.py [YYYY-MM-DD ...]` | `detection/inputs/radar.tif`, `post.tif`; `prediction/data/radar-grid/*.npz` |
| Sentinel-2 L2A, Planetary Computer | Optical cross-check (23 Feb, 30 Mar, 24 Apr, 22 Aug 2018) | Same STAC API, collection `sentinel-2-l2a` | No | `node download.mjs` (detection) | `detection/inputs/2018*.tif` |
| JRC Global Surface Water v1.3 occurrence | Permanent water mask, radar QC, cell seasonality | Planetary Computer collection `jrc-gsw` (or `https://global-surface-water.appspot.com/download`) | No | `node download.mjs` (collection `jrc-gsw`), then `python prepare.py` | `detection/inputs/occurrence.tif` (copied to `prediction/data/`) |
| Copernicus DEM GLO-30 | Terrain context and cell elevation | `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N09_00_E076_00_DEM/Copernicus_DSM_COG_10_N09_00_E076_00_DEM.tif` | No | shipped as `detection/window.asc` (Phase 1 subset of this tile; recipe in `detection/README.md`); `python prepare.py` resamples it | `detection/inputs/elevation.tif` |
| IMD Pune 0.25° gridded daily rainfall (binary `.grd`, one file per year) | Basin-mean observed rain, antecedent-rain index, runoff index | `https://imdpune.gov.in/cmpg/Griddata/RF25.php` (form download per year) | No | `cd prediction && python fetch_basin_rain.py imd` | `prediction/data/imd-basin.csv` |
| NOAA GEFSv12 reforecast APCP (0.25°, 5 members) | Forecast rain, bias-corrected | `https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast/` (AWS Open Data; GRIB2 messages read by byte range from the `.idx` files) | No | `python fetch_basin_rain.py gefs` | `prediction/data/gefs-basin.csv` (each row keeps its URL and byte range) |
| HydroBASINS level 8 | Basin mask for rainfall averaging | `https://www.hydrosheds.org/products/hydrobasins` | No (free registration not needed for direct download) | shipped | `prediction/data/catchments.geojson` |
| CWC Kerala flood study (2018) | Event context only (Malakkara peak, dam releases) | `https://cwc.gov.in` (study report PDF) | No | shipped | `prediction/data/cwc-observations.csv` |
| GloFAS v4 reforecast discharge | **Not used.** Request parameters for the 13 and 17 Aug 2018 starts are saved in `phase1/forecast-selections.json` | Copernicus EWDS (`cems-glofas-reforecast`) | **Yes** | — | — |
| ECMWF TIGGE ensemble | **Not used** (GEFSv12 reforecast used instead). Phase 1 catalogue match in `phase1/forecast-selections.json`. Public release is delayed 48 h after initialisation | ECMWF | **Yes** | — | — |
| GPM IMERG half-hourly, SMAP L3 soil moisture | **Not used.** Phase 1 records the catalogue slots (`phase1/GPM_3IMERGHH*.`, `phase1/SPL3SMP*`); pixel downloads returned HTTP 401 without a login | NASA Earthdata | **Yes** | `cd phase1 && npm ci --ignore-scripts && npm run public` (metadata only) | `phase1/` |
| ERA5-Land soil moisture | **Not used.** | Copernicus CDS | **Yes** | — | — |

## Steps

1. Install the rebuild dependencies: `pip install -r requirements-rebuild.txt`. For the Sentinel subsets you also need Node.js 24 (`npm ci --ignore-scripts` in `detection/`).
2. Work in a clean copy. Each script caches downloads under `raw/` or `cache/`, which git ignores.
3. Run the commands in the table. Public services can throttle requests. Re-running resumes completed pieces.
4. Check the returned scene IDs against `detection/sources.json` and `prediction/data/radar-scenes.json`. Planetary Computer occasionally reprocesses items.
5. Run `python run_demo.py`. The checks in each `verify.py` and the integrated check must pass.

Allow about 1 GB of disk for working files. The rebuild of all 125 radar dates reads only the window by range request and takes roughly 20–40 minutes, depending on the connection.

## Adding the account-based products (future work)

To replace the rainfall-derived proxies with real discharge and soil moisture:
- **GloFAS reforecast:** register at the Copernicus Early Warning Data Store, install `cdsapi`, and request `cems-glofas-reforecast` for 13 and 17 Aug 2018 at the Pamba / Achankovil / Manimala outlets. This is retrospective data.
- **ERA5-Land soil moisture** (`reanalysis-era5-land`, `volumetric_soil_water_layer_1`, hourly) from the Copernicus CDS, or SMAP L3 from NASA Earthdata. Label them as reanalysis or satellite *observations*, and use only values up to issue − 24 h.
