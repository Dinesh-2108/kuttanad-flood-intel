# Reproduce and inspect Phase 1

## Offline inspection

Extract the entire ZIP. Open index.html locally. The radar images, rainfall chart and catchment diagram are embedded. The original terrain inspection remains in preview.html. No server, account or model is needed.

In QGIS load study-area.geojson, footprints.geojson and catchments.geojson as vectors. Use outline-only styling for footprints. Load window.asc, terrain.asc, vv.asc and vh.asc as rasters, keeping each matching .prj beside it. Use CRS transformation on display. Set the project to EPSG:32643 and zoom to the study rectangle. Import rainfall.csv as delimited points with longitude_E as X and latitude_N as Y in EPSG:4326. Filter by IMD_date. The centres of the two coarse cells lie outside the rectangle while their nominal support overlaps it.

| Layer | Opened sample | Expected check |
|---|---|---|
| window | 361 × 289 terrain centres, EPSG:4326 | First and last centres include boundary coordinates. One arcsecond spacing. Elevation in metres relative to EGM2008. |
| terrain | Original 32 × 32 patch | Northwest centre 76.37° E, 9.46° N. Range −8.288 to 5.816 m. |
| vv and vh | 256 × 256 per band, EPSG:32643, 10 m spacing | Lower-left corner 649220 E, 1044720 N. All 65,536 values in each band are positive and finite. VV spans 0.001197–13.364915 and VH spans 0.000623–0.367693 in linear gamma-zero power. Only the preview converts to decibels. |
| rainfall | 46 IMD values on 23 dates | Both points are at 9.50° N. All values passed the finite and nonnegative check. This is a basic range check only. |

## Repeat the checks

Node 24.21.0 was used on Windows. The package declares Node 22–24. The reviewer reproduced the original terrain script on Node 22. Only the full Node 24 workflow was tested here. Use npm and a tar executable for the online rebuild. The offline check uses only built-in Node modules.

Run from the extracted directory.

```sh
node verify.mjs
```

To refresh public samples, work in a copy because the following commands replace generated files. Allow several hundred MB for downloads, unpacked drainage files and installed libraries. No national radar download is needed.

```sh
npm ci --ignore-scripts
npm run terrain
npm run radar
npm run scenes
npm run public
npm run preview
npm test
```

* Terrain downloads the public Copernicus tile and extracts both windows. Source SHA-256 is 41e01d500c614d505254f5026693e148c0956b8f0e8aa6cc03bdb81c1fbe204a.
* Radar requests a temporary public Planetary Computer read signature and reads small byte ranges from the terrain-corrected product. No signature is saved. This sample is a derived product. For original GRD use the free CDSE links in scenes.csv or [Copernicus Browser](https://dataspace.copernicus.eu/browser/). Match time, orbit and product ID. Keep annotations and calibration files. Some downloads require sign-in. Earth Search AWS assets may incur requester charges.
* Scenes repeats the February, July and August CDSE queries, calculates polygon overlap and saves metadata. It retains the original optical record. The monthly search is restricted to August. February and July are selected single days.
* Public downloads IMD 2018 NetCDF, NASA CMR metadata, HydroBASINS Asia level 8 and two provider constraint tables. The cache directory is reused. For fresh results use a new extracted copy. Windows tar supports the source ZIP. On systems without ZIP support use bsdtar as tar. The script checks every expected NASA start timestamp and tests all requested fields against each provider selection.
* The inventory, source notes and CWC transcription are curated records. Refresh them manually if upstream versions change. The checksum manifest describes the delivered snapshot. A changed catalogue timestamp or record order may alter file hashes. Inspect differences before accepting a new snapshot.

## Restricted data and remaining checks

These steps are instructions for later access. The package contains no credentials and makes no claim that these fields were opened.

1. **NASA.** Sign into [Earthdata Search](https://search.earthdata.nasa.gov/). Use the study rectangle, 1–23 August UTC and the exact granule titles in the two coverage tables. Select IMERG Final half-hour V07 and SMAP SPL3SMP V009. Prefer spatial subsetting where offered. Start with one day before retrieving the full period. Check coordinate order, scale, fill values and timestamps. For IMERG inspect precipitation and precipitationQualityIndex. For rates in mm/h, multiply each valid half-hour by 0.5 and sum. Require 48 valid slots per UTC day for a complete total. Report incomplete days separately. Compare with IMD only after matching accumulation windows, including the Indian reporting-day offset. For SMAP inspect AM and PM soil moisture, retrieval quality and surface flags under the V009 definitions. Record valid fractions, water contamination and gaps. Daily file presence cannot establish a valid overpass.
2. **TIGGE.** Open [ECDS](https://ecds.ecmwf.int/datasets/tigge-forecasts), accept the applicable licence and enter ec13 or ec17 from forecast-selections.json. Use the request object as form selections and the separate north/west/south/east box. Select GRIB. Start with the 13 August control run. Inspect the returned grid and values before requesting further dates.
3. **GloFAS.** In [EWDS](https://ewds.climate.copernicus.eu/datasets/cems-glofas-reforecast) use glo13 or glo17, legacy v4, control reforecast, daily mean discharge and GRIB2. Enter 2025 in the reference year field and 2018 in the historical year field. Keep both dates in every export. The saved selections are form evidence, not submitted jobs.
4. **Inspect forecast files.** With ecCodes run the following on each downloaded GRIB file. Compare metadata against the requested endpoints, then inspect multiple river cells in QGIS. Record missing values, units, actual issue availability and the selected reach.

```sh
grib_ls -p shortName,units,dataDate,dataTime,startStep,endStep,validityDate,validityTime,gridType,Ni,Nj,iDirectionIncrementInDegrees,jDirectionIncrementInDegrees,numberOfMissing sample.grib
```

## Credit and reuse

Contains modified Copernicus Sentinel data (2018). Radar processing by Microsoft Planetary Computer. Original catalogue records from CDSE, Element 84 and NASA CMR. Cite NASA product versions when using downloaded observations.

Terrain adapted from Copernicus DEM GLO-30. © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. See [DEM terms](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM).

HydroBASINS subset from WWF HydroSHEDS, Lehner and Grill (2013), [source and licence](https://www.hydrosheds.org/products/hydrobasins). Rainfall sample from IMD Pune, credit Pai et al. (2014). CWC measurements were transcribed from its 2018 Kerala study. Follow the links and terms in inventory.csv. Check redistribution terms before publishing third-party extracts. If necessary publish the retrieval scripts and omit restricted data. The local repository has no public remote.
