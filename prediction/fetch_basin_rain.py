"""Phase 3 revision: basin-average rainfall inputs.

1. IMD 0.25 deg gauge grid, 2015-2018: daily mean over all grid cells whose centres fall in
   the 11 HydroBASINS level-8 units of data/catchments.geojson (the rivers that drain to
   Kuttanad), plus the two original point cells. -> data/imd-basin.csv
2. NOAA GEFSv12 reforecast APCP, 0.25 deg: the same basin mean and the original point
   (9.5N 76.75E) for every non-overlapping 6 h interval. Inits: every radar label date minus
   1, 2 and 3 days (control member, out to 24/48/72 h) and the four case-study cycles
   (5 members, 72 h). Each GRIB message is fetched by byte range from the .idx. -> data/gefs-basin.csv
Network: imdpune.gov.in, noaa-gefs-retrospective.s3.amazonaws.com.
"""
from pathlib import Path
from datetime import date, timedelta, datetime
import json, re, subprocess, sys, csv, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from shapely.geometry import shape, Point
from shapely.ops import unary_union

CACHE = Path("cache"); CACHE.mkdir(exist_ok=True)
basins = unary_union([shape(f["geometry"]) for f in json.loads(Path("data/catchments.geojson").read_text())["features"]])
GRID = [(round(lat, 2), round(lon, 2)) for lat in np.arange(8.75, 10.26, 0.25) for lon in np.arange(76.0, 77.51, 0.25)
        if basins.contains(Point(lon, lat))]

def imd():
    import netCDF4
    rows = []
    for year in (2015, 2016, 2017, 2018, 2019):
        path = CACHE / f"imd-{year}.nc"
        if not path.exists():
            subprocess.check_call(["curl", "-fsSL", "--retry", "3", "-d", f"RF25={year}", "https://imdpune.gov.in/cmpg/Griddata/RF25.php", "-o", str(path)])
        ds = netCDF4.Dataset(path)
        names = {v.lower(): v for v in ds.variables}
        lon = np.round(ds.variables[names.get("longitude", "LONGITUDE")][:].astype(float), 2)
        lat = np.round(ds.variables[names.get("latitude", "LATITUDE")][:].astype(float), 2)
        tvar = ds.variables[names.get("time", "TIME")]
        rain = ds.variables[names.get("rainfall", "RAINFALL")]
        days = [date(1900, 12, 31) + timedelta(days=float(t)) for t in tvar[:]] if "1900-12-31" in tvar.units else None
        if days is None:
            import cftime
            days = [d.date() if hasattr(d, "date") else date(d.year, d.month, d.day) for d in cftime.num2date(tvar[:], tvar.units)]
        idx = [(int(np.where(lat == a)[0][0]), int(np.where(lon == b)[0][0])) for a, b in GRID]
        iu = (int(np.where(lat == 9.5)[0][0]), int(np.where(lon == 76.75)[0][0]))
        ic = (int(np.where(lat == 9.5)[0][0]), int(np.where(lon == 76.5)[0][0]))
        for k, d in enumerate(days):
            field = np.ma.filled(rain[k], np.nan).astype(float)
            vals = np.array([field[i, j] for i, j in idx])
            assert np.all(np.isfinite(vals)) and np.all(vals >= 0), d
            rows.append([d.isoformat(), round(float(vals.mean()), 3), round(float(field[iu]), 3), round(float(field[ic]), 3), len(vals)])
    with open("data/imd-basin.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "basin_mm", "upstream_mm", "coastal_mm", "basin_cells"]); w.writerows(rows)
    print("IMD rows", len(rows), "basin cells", len(GRID), GRID)

ROOT = "https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast"

def fetch(url, span=None):
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={span}"} if span else {})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception:
            if attempt == 4: raise
            time.sleep(3 * (attempt + 1))

def task(job):
    import eccodes as grib
    cycle, member, lead = job
    out = CACHE / "gefs" / f"{cycle}-{member}-{lead}.json"
    if out.exists(): return json.loads(out.read_text())
    url = f"{ROOT}/{cycle[:4]}/{cycle}/{member}/Days:1-10/apcp_sfc_{cycle}_{member}.grib2"
    index = fetch(url + ".idx").decode().splitlines()
    rows = []
    for line, nxt in zip(index, index[1:]):
        m = re.search(r":(\d+)-(\d+) hour acc fcst", line)
        a, b = map(int, m.groups())
        if b - a != 6 or b > lead: continue
        s, e = int(line.split(":")[1]), int(nxt.split(":")[1])
        payload = fetch(url, f"{s}-{e-1}"); assert len(payload) == e - s
        h = grib.codes_new_from_message(payload)
        try:
            assert grib.codes_get(h, "shortName") == "tp" and grib.codes_get(h, "units") == "kg m**-2"
            assert grib.codes_get(h, "dataDate") == int(cycle[:8]) and grib.codes_get(h, "dataTime") == 0
            assert grib.codes_get(h, "startStep") == a and grib.codes_get(h, "endStep") == b
            vals = []
            for la, lo in GRID + [(9.5, 76.75)]:
                c = grib.codes_grib_find_nearest(h, la, lo)[0]
                assert c["distance"] < 0.01 and 0 <= c["value"] < 1000
                vals.append(c["value"])
        finally:
            grib.codes_release(h)
        rows.append([cycle, member, a, b, round(float(np.mean(vals[:-1])), 4), round(vals[-1], 5), url, s, e - 1])
    assert len(rows) == lead // 6, (job, len(rows))
    out.parent.mkdir(exist_ok=True); out.write_text(json.dumps(rows))
    return rows

def gefs():
    labels = sorted(date.fromisoformat(k) for k in json.loads(Path("data/radar-scenes.json").read_text()))
    jobs = {}
    for L in labels:
        for d in (1, 2, 3):
            cyc = (L - timedelta(days=d)).strftime("%Y%m%d00")
            jobs[(cyc, "c00")] = max(jobs.get((cyc, "c00"), 0), 24 * d)
    for d in (13, 17, 18, 24):
        for m in ("c00", "p01", "p02", "p03", "p04"):
            jobs[(f"201808{d:02d}00", m)] = 72
    work = sorted((c, m, l) for (c, m), l in jobs.items())
    print("GEFS jobs", len(work), flush=True)
    records = {}
    with ThreadPoolExecutor(8) as pool:
        for n, rows in enumerate(pool.map(task, work)):
            for r in rows: records[(r[0], r[1], r[3])] = r
            if n % 50 == 0: print(n, flush=True)
    with open("data/gefs-basin.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["init_utc", "member", "start_h", "end_h", "basin_mm", "point_mm", "source", "first_byte", "last_byte"])
        w.writerows(records[k] for k in sorted(records))
    print("GEFS rows", len(records))

if __name__ == "__main__":
    which = sys.argv[1:] or ["imd", "gefs"]
    if "imd" in which: imd()
    if "gefs" in which: gefs()
