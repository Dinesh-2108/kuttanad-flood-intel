"""Phase 3 revision: per-pixel radar masks -> 1 km cell tables, radar QC and cell geometry.

Inputs : data/radar-grid/<date>.npz (packed water/valid masks from fetch_radar_grid.py),
         data/area.tif, data/occurrence.tif (JRC GSW 1984-2015), data/elevation.tif (GLO-30),
         data/radar-scenes.json.
Outputs: data/cell-fractions.csv  (date, cell, valid and dark counts of non-permanent land)
         data/radar-qc.csv        (per-scene window fraction and permanent-water darkness check)
         data/cells.geojson       (1 km analysis cells in WGS 84 with static attributes)
"""
from pathlib import Path
import csv, json
import numpy as np
import rasterio
from rasterio.warp import transform_geom

H, W, S = 990, 1200, 100          # Phase 2 grid (10 m, UTM 43N) and 1 km cells
X0, Y0 = 644500, 1051000
PERMANENT = 90                    # JRC occurrence (%) treated as permanent water
QC_MIN_DARK = 0.60                # permanent-water pixels must be at least 60% dark

def read(name):
    with rasterio.open(f"data/{name}") as src:
        return src.read(1)

area = read("area.tif") > 0
occ = read("occurrence.tif"); elev = read("elevation.tif")
perm = area & (occ >= PERMANENT); land = area & (occ < PERMANENT)
rows_, cols_ = np.mgrid[0:H, 0:W]
cell = (rows_ // S) * (W // S) + (cols_ // S)
ncell = (H // S + 1) * (W // S)
land_px = np.bincount(cell[land], minlength=ncell)
scenes = json.loads(Path("data/radar-scenes.json").read_text())

def unpack(path):
    z = np.load(path); shape = tuple(z["shape"])
    return (np.unpackbits(z["valid"])[: H * W].reshape(shape).astype(bool),
            np.unpackbits(z["water"])[: H * W].reshape(shape).astype(bool))

frac_rows, qc_rows = [], []
for day in sorted(scenes):
    valid, water = unpack(f"data/radar-grid/{day}.npz")
    lv = np.bincount(cell[land & valid], minlength=ncell)
    lw = np.bincount(cell[land & water], minlength=ncell)
    for c in range(ncell):
        if land_px[c]:
            frac_rows.append([day, c, int(lv[c]), int(lw[c])])
    pv = perm & valid
    perm_dark = float(water[pv].mean())
    end = max(s["end"] for s in scenes[day])
    qc_rows.append([day, end, int(valid.sum()), round(float(water[valid].mean()), 6),
                    round(float(water[land & valid].mean()), 6), int(pv.sum()), round(perm_dark, 4),
                    "pass" if perm_dark >= QC_MIN_DARK else "fail"])

with open("data/cell-fractions.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "cell", "land_valid_px", "land_dark_px"]); w.writerows(frac_rows)
with open("data/radar-qc.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "acquisition_end_utc", "valid_px", "window_dark_fraction", "land_dark_fraction",
                "permanent_water_px", "permanent_water_dark_share", "qc"])
    w.writerows(qc_rows)

features = []
for c in range(ncell):
    if not land_px[c]:
        continue
    r, k = divmod(c, W // S)
    x0, x1 = X0 + k * S * 10, X0 + min((k + 1) * S, W) * 10
    y0, y1 = Y0 - r * S * 10, Y0 - min((r + 1) * S, H) * 10
    geom = transform_geom("EPSG:32643", "EPSG:4326",
                          {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]},
                          precision=6)
    m = (cell == c) & land
    cx, cy = transform_geom("EPSG:32643", "EPSG:4326", {"type": "Point", "coordinates": [(x0 + x1) / 2, (y0 + y1) / 2]}, precision=5)["coordinates"]
    features.append({"type": "Feature", "geometry": geom, "properties": {
        "cell": c, "row": int(r), "col": int(k), "lon": cx, "lat": cy,
        "land_px": int(land_px[c]), "permanent_water_px": int(((cell == c) & perm).sum()),
        "assessed": bool(land_px[c] >= 0.5 * S * S),
        "median_elevation_m": round(float(np.median(elev[m])), 2),
        "mean_jrc_occurrence": round(float(occ[m].mean()), 2)}})
Path("data/cells.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}))
print(len(qc_rows), "scenes;", sum(f["properties"]["assessed"] for f in features), "assessed cells of", len(features))
print("QC failures:", [r[0] for r in qc_rows if r[-1] == "fail"])
