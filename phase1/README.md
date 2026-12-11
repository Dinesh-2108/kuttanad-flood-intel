# Kuttanad flood study · Phase 1

**Revised 11 December 2026 IST · Study area and data readiness**

Open [the offline evidence preview](index.html) first. The [inventory](inventory.csv) gives sources, dates, processing, terms and limitations. The [review response](REVIEW.md) summarizes data-readiness checks. [Reproduction instructions](RUN.md) cover the included files and restricted downloads.

## Study decision

The mapping window spans 76.32–76.42° E and 9.42–9.50° N in the Kuttanad lowlands of Kerala. It covers about 97.6 km² (11 × 9 km). Longitude comes first in study-area.geojson. The rectangle keeps a 10 m layer near one million cells on a laptop. It includes a complex landscape where persistent water, managed fields and seasonal flooding can look similar in radar imagery.

The [Kerala post-disaster assessment](https://sdma.kerala.gov.in/wp-content/uploads/2019/03/PDNA-report-FINAL-FEB-2019_compressed.pdf#page=34) describes inflow from several rivers and limited drainage through Vembanad Lake and Thottappally. Regional rainfall, storage, releases and outlet operation matter even when the mapped area is small.

## Event and acquisition timeline

Dates are in 2018. Satellite times use UTC. Indian report dates retain the source calendar.

| Date | Evidence and interpretation |
|---|---|
| 22 February | Sentinel-1A descending track 165 covers the window. Use as a dry-season comparison after checking irrigation and crop state. Dry season does not guarantee dry pixels. |
| July and 28 July | The [Kerala flood memorandum](https://sdma.kerala.gov.in/wp-content/uploads/2019/08/Memorandum2-Floods-2018.pdf#page=12) describes flooding already under way in Kuttanad in July. The 28 July pass is a wet-season comparison. |
| 9 August | Last local Sentinel-1 observation before the main rainfall episode. CDSE returned no intersecting GRD acquisition from 10 through 20 August inclusive. The 12-day interval between passes misses the peak period. |
| 15–17 August | Intense rainfall. The two sampled IMD cells report 100.32 and 107.23 mm on the 16th. The [Central Water Commission](https://sdma.kerala.gov.in/wp-content/uploads/2020/08/CWC-Report-on-Kerala-Floods.pdf#page=36) reports the Pamba peak at Malakkara on 16 August, 2,900 m³/s at EL 9.58 m. This is a station reading. The date and depth of maximum inundation inside the window remain unknown. |
| 15–19 August | CWC reports Kakki releases of 488, 899, 443, 356 and 309 m³/s respectively. See cwc-observations.csv. These retrospective figures alone cannot establish the contribution of releases to flooding. |
| 21 August | Sentinel-1A descending 165 at 00:41 and ascending 173 at 13:06. Use the first for like-orbit comparison. Inspect the second separately because incidence geometry and water conditions differ. |
| 22 August | Optional Sentinel-2B L2A tile 43PFL has 41.21% scene cloud. Check local SCL, shadows and nodata. The reprocessed edition and earlier edition represent the same observation. |
| 27 August | Sentinel-1B descending 165 supplies a persistence or recession check. Two adjacent slices cover approximately 92.55% and 7.36% by catalogue geometry. Inspect the seam and retain any uncovered strip as unknown. Ascending 173 also covers the window. |

[Scene table](scenes.csv) gives eight CDSE products and their exact times. Footprints describe geometry only. The original Earth Search records remain for provenance. Their different product suffixes do not imply extra acquisitions. Use matching processing, orbit, calibration and alignment for comparisons. Wind, vegetation, buildings and wet soil can change backscatter.

## Spatial units

Use the entire study window as **one experimental likelihood reporting unit per lead** until independent evidence supports smaller units. Satellite observations can describe finer spatial variation. One IMERG cell is roughly window-sized, about four GloFAS cell areas fit the window and a 36 km SMAP cell has roughly 13 times its area. Actual intersecting cell counts depend on alignment. Resampling adds no measurement detail.

The supplied catchments.geojson contains 11 HydroBASINS Asia level-8 polygons. Group by NEXT_SINK. These are reproducible regional drainage proxies for studying the Pamba, Achankovil, Manimala and Meenachil inflows. Confirm named reaches against gauges before assigning river-specific results. Managed connections and diversions can cross mapped divides.

| Outlet group | Polygons | Approximate upstream area | Use |
|---|---:|---:|---|
| 4080029720 | 9 | 3,955 km² | Southern upstream drainage |
| 4080029750 | 1 | 1,319 km² | Northern drainage context |
| 4080029730 | 1 | 544 km² | Local coastal context, keep separate |

For each group and time interval, weight valid rainfall or soil-moisture cells by overlap area in UTM 43N. Divide by valid overlap and report the fraction covered. Leave empty groups missing. Match discharge to one routed channel near each relevant outlet using upstream area and channel position. Avoid summing nested reaches. The two IMD sample cells illustrate local conditions only. Basin means require the wider grid.

## Forecast data readiness

The old 15 August example is retired. Both proposed cycles match published TIGGE and GloFAS catalogue constraints. These checks do not establish that files were retrieved, that local cells are valid or that they were available at initialization.

| Nominal start at 00 UTC | +24 h | +48 h | +72 h | GloFAS reference run |
|---|---|---|---|---|
| 13 Aug 2018 | 14 Aug | 15 Aug | 16 Aug | 13 Aug 2025 |
| 17 Aug 2018 | 18 Aug | 19 Aug | 20 Aug | 17 Aug 2025 |

GloFAS v4 supplies a **retrospective reforecast** of the preceding 24-hour mean discharge at each endpoint. The later reference run and simulated historical start are distinct. The [operational archive](https://ewds.climate.copernicus.eu/datasets/cems-glofas-forecast) starts on 26 July 2023 in the saved provider record (operational-archive.json). It cannot supply an August 2018 operational run. The v4 reforecast schedule includes the 13th and 17th, with no 15th initialization. Historical GloFAS is reanalysis. Neither historical product can stand in for a contemporaneously issued discharge forecast.

TIGGE contains archived weather forecasts. Check GRIB run, lead, units, grid and accumulation intervals before using them. Difference successive cumulative rainfall totals only if their accumulation origin matches. Record actual availability separately from initialization. For an as-issued evaluation, admit only vintages demonstrably available by the declared decision time. If dissemination is unknown, label the experiment retrospective. Recompute effective lead if the decision time changes.

Keep future observed rain, later radar, retrospective releases, revised land products and IMERG Final outside earlier forecast inputs. ERA5 and ERA5-Land are reanalyses. Later observations may support evaluation. No Sentinel-1 pass directly verifies these six endpoints. The 21 August observation cannot be backdated.

## Reference evidence and limits

* The [Kerala memorandum, PDF page 16](https://sdma.kerala.gov.in/wp-content/uploads/2019/08/Memorandum2-Floods-2018.pdf#page=16) maps the study region within the statewide NRSC footprint for 16 July–28 August. Use it to check regional plausibility. A cumulative printed map cannot label a particular day or resolve 10 m pixels.
* The [published Kerala satellite assessment](https://sdma.kerala.gov.in/wp-content/uploads/2020/08/Satellite-based-assessment-of-the-August-2018-flood-in-parts-of-Kerala-India.pdf#page=7) includes Kuttanad and a 21 August Sentinel-1 map. Shared imagery limits independence. Compare broad patterns only.
* Malakkara provides separate timing evidence upstream. Its stage datum cannot establish local water depth. No independent, date-matched inundation labels have been verified. Reserve another event or period for evaluation before reporting skill.
* Exact Thottappally spillway and Thanneermukkom barrage operations, tide, local stages and full release histories remain unavailable. CWC discusses a Thottappally discharge constraint of 630 m³/s. Capacity alone cannot establish actual flow.
* The DEM includes flat patches at 0.50 and 1.50 m consistent with water-body editing. Check edit masks, vertical datum, embankments and drainage connectivity before any height-above-drainage analysis. Negative elevations are possible. No depth or damage inference is supported.
* Prefer 10 m Dynamic World probabilities from clear February–June 2018 observations for retrospective land context. Record valid counts and uncertainty. Keep 500 m MODIS as fallback. Separate seasonal water from missing observations using earlier JRC history. Confirm actual release vintages before any time-sensitive test.

This submission ends at data readiness. Any future predictions are experimental estimates and cannot serve as official warnings or operational forecasts.

