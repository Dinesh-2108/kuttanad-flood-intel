# Satellite-based flood detection in Kuttanad

**Phase 2 technical report · Kerala, India · August 2018**

[View the map](results/flood-map.png) · [Compare dates](index.html) · [Open the class raster](results/flood-extent.tif) · [Reproduce the analysis](README.md)

## Finding

On 21 August, **20.71 km²** showed a radar change consistent with open-water expansion relative to a three-date dry-season baseline. This represents **21.33%** of the assessed window. Some fields were already wet in July. The estimate includes seasonal and managed water and cannot establish how much flooding began during the mid-August rainfall episode.

| Question about the 21 August candidate area | Area |
|---|---:|
| How much met the main dry-season change rule? | 20.7146 km² |
| How much also changed markedly since 9 August? | 6.0183 km² |
| How much lacked a water signal on all five earlier passes? | 2.0944 km² |
| How much passed both stricter timing tests? | 1.8891 km² |
| How much still appeared water-like on 27 August? | 20.1157 km² |

The rows overlap. First observation describes the available satellite record. Flooding could have started between passes. Use the 6.02 km² layer for the narrower question of change since 9 August. Use the 2.09 km² layer when any earlier detection should disqualify a location.

![Classified flood extent](results/flood-map.png)

## 1. Study area and evidence

The Phase 1 rectangle spans 76.32–76.42° E and 9.42–9.50° N. Its western edge includes the Arabian Sea. Retaining the boundary keeps the comparison reproducible. The projected pixel-centre area is 97.1470 km². Phase 1 used a spherical approximation of 97.6 km². All areas below use the projected grid.

The [Kerala flood memorandum](https://sdma.kerala.gov.in/wp-content/uploads/2019/08/Memorandum2-Floods-2018.pdf#page=12) documents flooding in the Kuttanad backwaters in July. The [Central Water Commission study](https://sdma.kerala.gov.in/wp-content/uploads/2020/08/CWC-Report-on-Kerala-Floods.pdf#page=36) records a Pamba discharge peak at Malakkara on 16 August. There was no intersecting Sentinel-1 GRD acquisition from 10 through 20 August in the Phase 1 catalogue search. The 21 August map describes conditions after that river peak. The local maximum extent and its date remain unknown.

![Dated radar comparison](results/radar-dates.png)

All radar observations use descending relative orbit 165, IW, VV and VH, near 00:41 UTC. Sentinel-1A supplies the six dates below. Sentinel-1B provides the follow-up. Keeping the orbit fixed reduces changes in viewing geometry. The ascending 21 August pass has different geometry and was excluded.

| Acquisition | Role | Water-like area on common support |
|---|---|---:|
| 22 February | Dry-season baseline | 21.14 km² |
| 30 March | Dry-season baseline | 27.79 km² |
| 23 April | Dry-season baseline | 29.67 km² |
| 28 July | Earlier monsoon check | 36.06 km² |
| 9 August | Last pass before the main rainfall episode | 35.89 km² |
| 21 August | Target observation | 49.82 km² |
| 27 August | Two adjacent slices combined for follow-up | 50.31 km² |

The same darkness thresholds apply throughout. These totals include existing water. The dry composite contains 26.04 km² of water-like returns. Subtracting totals would mix expansion and disappearance at different locations. The mapped estimate follows individual pixels.

## 2. Reproducible detection rule

1. **Prepare comparable radar observations.** Read public [radiometrically terrain-corrected Sentinel-1](https://planetarycomputer.microsoft.com/dataset/sentinel-1-rtc) gamma-zero power. Check each tile’s CRS, spacing and alignment before combining. The products already include terrain correction. Average positive finite power over a 5 × 5 neighbourhood, requiring all 25 samples, then convert with 10 log10(power). This suppresses speckle at the cost of narrow features. Store hundredths of a dB and compare integer values so exact threshold ties are deterministic.
2. **Define support.** Use pixel centres inside the original rectangle in WGS 84 / UTM zone 43N (EPSG:32643). Require valid VV and VH on all six primary dates. Of 971,470 study cells, 151 lack complete support. Leave those and the outside margin unassessed. The valid denominator is 971,319 cells or 97.1319 km².
3. **Estimate an open-water signal.** Otsu’s two-class histogram split maximizes between-class variance separately for each 21 August band. Use 0.1 dB bins over −45 to +15 dB, clipping tails for threshold fitting. The resulting rule requires VV below −12.0 dB AND VH below −17.1 dB. Low returns in both channels are consistent with smooth water. Otsu has no knowledge of floods and can separate other surface types.
4. **Identify likely persistent or frequent water.** Among event water pixels, flag those dark on all three dry dates and 28 July, or with at least 90% [JRC Global Surface Water](https://planetarycomputer.microsoft.com/dataset/jrc-gsw) occurrence. This conservative proxy cannot prove year-round permanence. The ~30 m Landsat product was sampled by nearest neighbour. Version 1.3 spans 1984–2020, including observations after the event, so it is retrospective context. Removing JRC leaves the candidate area unchanged here, although category assignments can change. The product is unsuitable as an as-issued 2018 predictor.
5. **Measure local change.** Take the per-band median of the three February–April observations. Require the event pixel to be water-like, outside the frequent-water class and outside the dry composite water class. Require both bands to fall by at least 3 dB from their respective medians, approximately a halving of power. Keep eight-connected patches of at least 25 cells (0.25 ha). Smaller patches, totalling 0.2998 km², remain uncertain. These are transparent screening choices without fitted reference labels.
6. **Check timing.** The recent subset additionally requires absence of the dual-dark signal on 9 August and at least 3 dB decline in both channels since then. The first-observed subset requires absence of that signal on all five earlier dates. Neither test proves flood onset. Among primary candidates, 14.23 km² already appeared water-like on 28 July and 11.29 km² did so on at least one dry-season date.
7. **Check persistence.** Mosaic the two 27 August slices by averaging valid overlapping linear powers and retaining single valid observations. Apply the same smoothing, validity and darkness rules. The actual raster mosaic supplied usable values across the full primary support despite the small gap suggested by catalogue outlines. Within the candidates, 20.12 km² retained the signal and 0.60 km² lost it. Loss could reflect a rougher surface or changed vegetation. The follow-up does not affect the earlier detection.

## 3. Area accounting

Each 10 × 10 m cell contributes 0.0001 km². The nominal grid spacing exceeds the detail supported by the original radar resolution and 50 m smoothing footprint. Four decimals below allow exact count reconciliation.

| Raster code | Interpretation | Cells | km² |
|---:|---|---:|---:|
| 0 | No dual-band event water signal. Flooding can still be hidden. | 473,097 | 47.3097 |
| 1 | Potential inundation relative to the dry composite | 207,146 | 20.7146 |
| 2 | Likely persistent or frequent water | 101,398 | 10.1398 |
| 3 | Other event water with insufficient change evidence | 189,678 | 18.9678 |
| 255 | Unassessed inside the rectangle, also used for the exterior margin | 151 inside | 0.0151 inside |

The largest connected component of high-occurrence water touching the west boundary provides a coastal proxy. It covers 5.2243 km² of valid support, including 5.2206 km² of class 2 and **zero** candidate pixels. The map shades that part of class 2 separately. This proxy is not a surveyed shoreline. The headline percentage includes the coastal area in its denominator.

## 4. Reference comparison

**Documented event.** The [published Kerala satellite assessment, Figure 3](https://sdma.kerala.gov.in/wp-content/uploads/2020/08/Satellite-based-assessment-of-the-August-2018-flood-in-parts-of-Kerala-India.pdf#page=7) highlights extensive expansion in Kuttanad on 21 August and slow recession. Here the orange patches concentrate inland, alongside channels and across field-shaped blocks. The high persistence on 27 August is consistent with prolonged wet conditions. The paper shares the 21 August sensor and covers a larger region. Its regional area cannot independently validate this rectangle.

The [Kerala government / NRSC map, PDF page 16](https://sdma.kerala.gov.in/wp-content/uploads/2019/08/Memorandum2-Floods-2018.pdf#page=16) places the region within the July–August flood footprint. It combines 16 July–28 August observations. A cumulative printed map and an upstream gauge peak support the event interpretation but cannot label individual local pixels. Independent flood precision, recall, F1 and IoU are therefore unavailable.

**Complementary optical comparison.** Four Sentinel-2 Level-2A observations of tile 43PFL provide a separate water-change proxy. The 22 August observation follows the radar pass by about 28.5 hours. The downloaded Microsoft catalogue edition uses processing baseline 02.12 and reports 31.29% tile cloud. Phase 1 also identified a later reprocessing with a different cloud estimate. Each acquisition is counted once.

![Optical evidence and disagreement](results/optical-check.png)

Average complete 2 × 2 blocks of the 10 m bands onto the native 20 m SWIR and scene-classification grid. Keep SCL vegetation, bare ground and water (4, 5, 6), positive green, NIR and SWIR values, and require all neighbours in a 3 × 3 window to pass. This removes a one-cell border around excluded clouds, shadows and other uncertain pixels. The true-colour examples retain clouds for inspection.

Compute MNDWI = (green − SWIR1) / (green + SWIR1). Require at least two usable observations from 23 February, 30 March and 24 April. Optical expansion means the median earlier index was at most zero and the 22 August value exceeded zero. Require all four underlying radar cells to be assessed. Two or more candidate cells count as a positive 20 m radar cell, including ties. The optical proxy was held outside the detection rule.

Only **91,285 cells (36.514 km², about 37.6% of assessed area)** had paired optical support. This includes 17,014 of 54,799 aggregated radar-positive cells, about 31%. Cloud gaps are spatially uneven. Do not extrapolate these results to the full rectangle.

| 20 m cells | Optical expansion | No optical expansion |
|---|---:|---:|
| Radar candidate | 13,809 | 3,205 |
| No radar candidate | 9,165 | 65,106 |

Treating the optical rule as the comparison label gives **precision 0.812, recall 0.601, F1 0.691 and IoU 0.527**. These measure cross-sensor agreement. Precision divides the overlap by radar positives, recall by optical positives, IoU by the union and F1 is the harmonic mean of precision and recall. Adjacent cells share spatial information.

The optical rule identifies more expansion. At 76.382748° E, 9.438296° N, all four radar cells are candidates, but the earlier optical index was already positive (+0.097), so the optical rule records no expansion. At 76.384312° E, 9.465055° N, the optical index rose from −0.376 to +0.773 while none of the four radar cells qualified. These deliberately selected interiors illustrate disagreement. See [inspection points](results/inspection-points.csv).

For event water presence alone, F1 was 0.963 across 114,499 usable cells. That easier comparison includes existing water and uses different support. Quoting it as flood detection accuracy would be misleading.

## 5. Sensitivity and limitations

* **Decision settings.** One-at-a-time tests produced 16.65–22.62 km². Raising both darkness cutoffs by 1 dB admits more baseline water, reducing estimated expansion. Reducing the required drop to 2 dB increases it. This range describes tested settings and has no statistical confidence level. Changing the optical cutoff to −0.1 or +0.1 gives agreement F1 values of 0.685 and 0.716. See [radar sensitivity](results/sensitivity.csv) and [optical checks](results/optical-agreement.csv).
* **False positives.** Irrigation, normal paddy cycles, smooth saturated soil, radar shadow and changed acquisition conditions can mimic inundation. The rectangular pattern visible in both sensors is consistent with managed fields. The three-date baseline reduces dependence on one pass but can hide intermittent water.
* **False negatives.** Wind-roughened water, vegetation, buildings and double-bounce scattering can remain bright during flooding. Requiring both channels to darken and filtering small patches can miss narrow channels or scattered flooding. Class 0 does not establish safety.
* **Terrain.** The Phase 1 Copernicus surface model gives candidate elevation percentiles of −1.48, −0.57 and +1.65 m (10th, median and 90th, EGM2008). Low relief is plausible here. Edited water surfaces, structures and unresolved embankments limit interpretation. Terrain correction cannot eliminate every radar shadow. No arbitrary elevation cutoff was applied. Surface height cannot supply water depth.
* **Timing and validation.** The peak-period gap, changing water levels, residual optical haze, mixed pixels, registration uncertainty and incomplete clear coverage limit attribution. Independent contemporaneous surveyed boundaries and a separate event would be needed to test generalization. No damage, depth, warning or future flood claim is made.

## Sources and provenance

Accessed 11 December 2026 IST. [Source manifest](sources.json) records exact item identifiers, timestamps, asset URLs, clipping grids and processing editions. The JRC entry represents a multiyear aggregate. The Phase 1 DEM and window are included separately. Source links in this report identify the event references.

Contains modified Copernicus Sentinel data (2018). Radar terrain correction and access via Microsoft Planetary Computer. Optical data from Copernicus Sentinel-2. Water occurrence from the European Commission Joint Research Centre and Google, [Pekel et al. (2016)](https://doi.org/10.1038/nature20584). See the [run instructions](README.md) for terms, terrain credit and file definitions.
