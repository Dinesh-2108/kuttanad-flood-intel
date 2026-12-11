# Kuttanad flood intelligence · Phase 2

**Start here.** Extract the ZIP and open [index.html](index.html) in a browser. Move the divider or change either date. No server, credentials or internet connection is needed to view the supplied evidence.

The [technical report](REPORT.md) explains the method, findings, comparison and limits. The primary result is [flood-extent.tif](results/flood-extent.tif). Use [potential-inundation.tif](results/potential-inundation.tif) for a binary mask. The project continues the Kerala Phase 1 study at local checkpoint f4c25b1. Its study polygon and elevation subset are included so Phase 2 runs independently.

## Submission guide

| Requirement | Evidence |
|---|---|
| Pre-event and later imagery | [Six dated radar panels](results/radar-dates.png), 27 August mosaic in the viewer, [source records](sources.json) |
| Flood extent and permanent-water handling | [Labelled map](results/flood-map.png), class raster, coastal context, [area counts](results/classes.csv) |
| Complementary optical observations | [Sentinel-2 comparison](results/optical-check.png), paired MNDWI and agreement rasters |
| Evaluation | Report sections 4–5, [agreement table](results/optical-agreement.csv), [inspection locations](results/inspection-points.csv) and [sensitivity](results/sensitivity.csv) |
| Repeatability | Prepared GeoTIFFs, download and processing scripts, dependency versions, verification checks and snapshot hashes |

## Open in QGIS

Add study-area.geojson as an unfilled outline. Add results/flood-extent.tif and zoom to the layer. Use its embedded palette or assign the codes in results/classes.csv. The PNG separately highlights the coastal portion of class 2. Load results/coastal-context.tif to inspect that subset. Use EPSG:32643 and identify cells to inspect stored codes. To inspect comparison examples, load results/inspection-points.csv as longitude and latitude in EPSG:4326.

All output rasters use WGS 84 / UTM 43N. Their rectangular storage grid includes a margin beyond the study polygon. Categorical nodata is 255. Optical indices use −9999. The PNG figures are illustrations. Use the GeoTIFFs for spatial work.

| File under results/ | Meaning |
|---|---|
| flood-extent.tif | 0 no dual-dark event signal, 1 potential inundation, 2 frequent or persistent water, 3 other water |
| potential-inundation.tif | 1 primary candidate, 0 other assessed cells |
| recent-change.tif | 1 candidate also meeting the change test against 9 August |
| first-observed.tif | 1 candidate with no earlier dual-dark detection in five passes |
| timing.tif | 0 outside candidates, 1 neither stricter test, 2 recent only, 3 first observed only, 4 both |
| coastal-context.tif | 1 western connected frequent-water proxy, irrespective of event brightness |
| follow-up.tif | Within assessed candidates, 1 retains the signal on 27 August and 0 loses it. Other cells are nodata. |
| optical-comparison.tif | 20 m. 0 neither, 1 radar only, 2 optical only, 3 both. Missing comparisons remain nodata. |
| optical-index.tif | 20 m. Dry median and event MNDWI on paired valid support |
| summary.json | Machine-readable totals, thresholds, coverage, timing, follow-up and metrics |

## Reproduce from the supplied data

Tested with Python 3.12.10 on Windows. Use a regular Python installation with pip. From the extracted folder run the commands below in PowerShell. On macOS or Linux replace the executable path with .venv/bin/python. The initial dependency installation requires internet or locally cached wheels. Subsequent analysis works offline on a CPU.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe verify.py --snapshot
.\.venv\Scripts\python.exe detect.py
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe figures.py
```

Run the snapshot check before regenerating anything. It compares the delivered file bytes. Generated metadata, fonts and compression can differ across systems. The ordinary check compares data and internal consistency. The scripts overwrite the corresponding result files. Use a copy for experiments. The written report and HTML narrative describe the submitted settings and need updating if those settings change.

Expected counts are **971,319 assessed cells, 207,146 candidates, 60,183 recent-change cells, 20,944 first-observed cells and 91,285 paired optical cells**. The verification script reopens rasters, checks geometry, reconstructs the class rules, checks area accounting and timing, recomputes agreement and runs small synthetic tests. It writes four deliberately selected inspection points. Passing these tests establishes implementation consistency. It cannot establish physical flood accuracy.

## Rebuild the satellite subsets from public sources

This optional route requires Node.js 24 with npm, Python dependencies above and network access. Use a clean copy. Allow roughly 1 GB for working files and installed packages. Downloading uses partial reads of cloud-optimized TIFFs. Some public services can throttle requests. Retry the command to resume completed bands. Temporary read signatures are requested at runtime.

```powershell
npm ci --ignore-scripts
node download.mjs
.\.venv\Scripts\python.exe prepare.py
.\.venv\Scripts\python.exe detect.py
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe figures.py
```

The downloader writes temporary arrays and sidecar metadata under raw/. To refresh an existing cache use a new working copy. Check the returned scene IDs against the delivered sources.json before comparing results if the catalogue changes. No restricted Phase 1 weather accounts are needed.

The prepared inputs are compact. radar.tif stores six VV/VH pairs in chronological order. post.tif stores the two-band 27 August mosaic. Values are signed integers in hundredths of a dB with scale metadata 0.01. Apply that scale only once. Optical date files store 20 m blue, green, red, near-infrared, SWIR1 and SCL layers. Reflectance bands use the baseline 02.12 scale of 10,000. The index ratio cancels that common factor. SCL is categorical. area.tif marks the study polygon. occurrence.tif and elevation.tif preserve the coarser sources by nearest-neighbour sampling.

The supplied Phase 1 window.asc and window.prj derive from [Copernicus GLO-30 tile N09 E076](https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N09_00_E076_00_DEM/Copernicus_DSM_COG_10_N09_00_E076_00_DEM.tif). To recreate them with Phase 1, run its terrain command. Alternatively take the source point-grid window starting at zero-based column 1152 and row 1800, width 361 and height 289. The southwest cell centre is 76.32° E, 9.42° N and spacing is 1 arcsecond. The DEM only supplies descriptive context.

## Attribution and terms

Access date for Phase 2 inputs is 11 December 2026 IST. The source manifest lists acquisition times in UTC, product editions and unsigned asset links. The two 27 August entries identify slices within one pass. JRC dates describe aggregate coverage. Satellite detection uses observation times and produces no forecast.

* Contains modified Copernicus Sentinel data (2018). See [Copernicus terms](https://dataspace.copernicus.eu/terms-and-conditions). Credit Microsoft Planetary Computer for the RTC product and access.
* Global Surface Water v1.3 is from EC JRC / Google. Cite [Pekel et al.](https://doi.org/10.1038/nature20584) and check [JRC terms](https://global-surface-water.appspot.com/).
* Terrain adapted from Copernicus DEM GLO-30. © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. See [product licence](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM).

Preserve provider attribution when sharing. No hosted repository was published.
