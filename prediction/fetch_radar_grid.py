"""Rebuild per-pixel Sentinel-1 RTC water masks on the Phase 2 grid (Phase 3 revision).

Mirrors radar.mjs exactly (same scenes, grid, slice merging, 5x5 linear boxcar, 0.25 dB bins)
but keeps the spatial layout instead of a window histogram, so location-based state,
quality control and labels can be computed. Network: planetarycomputer.microsoft.com and
sentinel1euwestrtc.blob.core.windows.net. Output: cache/grid/<date>.npz (uint8 VV/VH bins,
255 = invalid) and data/radar-grid/<date>.npz (packed water and valid masks, shipped).
"""
from pathlib import Path
import json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import rasterio
from rasterio.windows import Window

W, H = 1200, 990
X0, Y0 = 644500, 1051000
ROOT = "https://planetarycomputer.microsoft.com/api/"
CACHE = Path("cache/grid"); SHIP = Path("data/radar-grid")
CACHE.mkdir(parents=True, exist_ok=True); SHIP.mkdir(parents=True, exist_ok=True)

def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.loads(r.read())
        except Exception:
            if attempt == 3: raise
            time.sleep(5 * (attempt + 1))

with rasterio.open("data/area.tif") as src:
    mask = src.read(1) > 0
scenes = json.loads(Path("data/radar-scenes.json").read_text())
token = get(ROOT + "sas/v1/token/sentinel-1-rtc")["token"]

def smooth(items, band):
    total = np.zeros((H, W)); count = np.zeros((H, W), np.uint8)
    for item in items:
        href = item["assets"][band]["href"] + "?" + token
        with rasterio.Env(GDAL_HTTP_MAX_RETRY=4, GDAL_HTTP_RETRY_DELAY=3, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
            with rasterio.open(href) as src:
                t = src.transform
                assert src.crs.to_epsg() == 32643 and t.a == 10 and t.e == -10
                col, row = (X0 - t.c) / 10, (t.f - Y0) / 10
                assert col == int(col) and row == int(row)
                a = src.read(1, window=Window(int(col), int(row), W, H), boundless=True, fill_value=0).astype(float)
        ok = (a > 0) & np.isfinite(a)
        total[ok] += a[ok]; count[ok] += 1
    has = count > 0
    mean = np.where(has, total / np.maximum(count, 1), 0.0)
    # 5x5 centred box: valid only when all 25 pixels have data (as radar.mjs).
    S = np.zeros((H + 1, W + 1)); C = np.zeros((H + 1, W + 1))
    S[1:, 1:] = mean.cumsum(0).cumsum(1); C[1:, 1:] = has.cumsum(0).cumsum(1)
    out = np.full((H, W), 255, np.uint8)
    ys, xs = np.mgrid[0:H, 0:W]
    inner = (ys >= 3) & (ys < H - 2) & (xs >= 3) & (xs < W - 2)
    y1 = np.clip(ys + 3, 0, H); x1 = np.clip(xs + 3, 0, W); y0 = np.clip(ys - 2, 0, H); x0 = np.clip(xs - 2, 0, W)
    box = lambda A: A[y1, x1] - A[y0, x1] - A[y1, x0] + A[y0, x0]
    cnt = box(C); s = box(S)
    good = inner & mask & (cnt == 25)
    with np.errstate(divide="ignore", invalid="ignore"):
        b = np.floor((10 * np.log10(s / 25) + 45) * 4)
    out[good] = np.clip(b[good], 0, 239).astype(np.uint8)
    return out

def one(day):
    target = CACHE / f"{day}.npz"
    if target.exists():
        return day, "cached"
    items = [get(s["url"]) for s in scenes[day]]
    vv = smooth(items, "vv"); vh = smooth(items, "vh")
    np.savez_compressed(target, vv=vv, vh=vh)
    valid = (vv < 255) & (vh < 255)
    water = valid & (vv < 120) & (vh < 92)
    np.savez_compressed(SHIP / f"{day}.npz", valid=np.packbits(valid), water=np.packbits(water), shape=np.array([H, W]))
    return day, int(valid.sum())

days = sorted(scenes) if len(sys.argv) < 2 else sys.argv[1:]
with ThreadPoolExecutor(3) as pool:
    for day, n in pool.map(one, days):
        print(day, n, flush=True)
