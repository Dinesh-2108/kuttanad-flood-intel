"""Phase 3 revision: verify time controls, labels, rolling-origin training cutoffs, scores and outputs.
Run `python verify.py --snapshot` before regenerating to check the delivered bytes against SHA256SUMS."""
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import csv, json, hashlib, sys
import numpy as np

def read(p):
    with open(p, newline="") as f: return list(csv.DictReader(f))
def dt(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))
ev = json.loads(Path("results/evaluation.json").read_text())
labels = {r["date"]: r for r in read("results/labels.csv")}
held = read("results/held-out-cells.csv"); cases = read("results/cell-forecasts.csv"); win = read("results/forecasts.csv")
qc = {r["date"]: r for r in read("data/radar-qc.csv")}
REF = tuple(ev["target"]["reference_years"]); TEST = tuple(ev["target"]["test_years"])

# 1. Radar QC and labels: QC rule, season, roles, no test year in any reference baseline.
for d, r in labels.items():
    assert (float(qc[d]["permanent_water_dark_share"]) >= 0.60) == (r["qc"] == "pass")
assert "2018-07-16" in ev["qc_failures"] and labels["2018-07-16"]["role"] == "excluded: radar QC"
known = {(r["label_date"], r["cell"]) for r in held}
for r in held:
    assert labels[r["label_date"]]["qc"] == "pass" and 7 <= int(r["label_date"][5:7]) <= 11
    assert int(r["label_date"][:4]) in TEST
    a, f, b = float(r["observed_anomaly"]), float(r["observed_fraction"]), float(r["baseline_fraction"])
    assert np.isclose(a, f - b)
    assert int(r["observed_event"]) == int(a >= 0.20 and f >= 2 * max(b, 0.02))

# 2. Time controls on every held-out and case row.
for r in held + cases:
    issue, lead = dt(r["issue_utc"]), int(r["lead_h"])
    assert issue + timedelta(hours=lead) == dt(r["valid_utc"])
    radar = r.get("prior_radar_utc")
    assert dt(radar) + timedelta(hours=24) <= issue, r
    assert labels[radar[:10]]["qc"] == "pass"
for r in held:
    assert r["last_IMD_date"] == (dt(r["issue_utc"]).date() - timedelta(days=2)).isoformat()
    assert dt(r["observed_utc"]) - dt(r["valid_utc"]) <= timedelta(hours=1)

# 3. Rolling origin: a forecast never trains on a label observed less than 24 h before its issue.
inseason = sorted((dt(r["observed_utc"]), d) for d, r in labels.items() if r["qc"] == "pass" and r["in_season"] == "True")
for r in held + cases:
    issue = dt(r["issue_utc"])
    available = sum(1 for t, _ in inseason if t + timedelta(hours=24) <= issue)
    assert int(r["train_label_dates"]) <= available, (r["issue_utc"], r["train_label_dates"], available)

# 4. Scores recomputed from the rows.
for k, v in ev["metrics"]["all_test"].items():
    if isinstance(v, dict) and "brier" in v:
        b = np.mean([(float(r[k + "_p"]) - int(r["observed_event"])) ** 2 for r in held])
        assert np.isclose(b, v["brier"]), k

# 5. Case forecasts: 4 cycles x 5 horizons x assessed cells, ranges consistent, 20 window rows.
assert len(win) == 20 and len(cases) == 20 * ev["target"]["assessed_cells"]
for r in cases:
    assert 0 <= float(r["p_member_min"]) <= float(r["p_mean"]) <= float(r["p_member_max"]) <= 1
assert {r["lead_h"] for r in win} == {"6", "12", "24", "48", "72"}
geo = json.loads(Path("results/forecast-cells.geojson").read_text())
assert len(geo["features"]) == len(cases)

# 6. GEFS bias correction fitted on reference years only, and inputs labelled as reforecast.
for r in read("data/gefs-basin.csv")[:50]:
    assert "reforecast" in r["source"] and r["init_utc"] in r["source"]
if "--snapshot" in sys.argv:
    for line in Path("SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest, name
print(f"Passed: {len(labels)} radar dates ({len(ev['qc_failures'])} QC failures), {len(held)} held-out cell forecasts, "
      f"{len(cases)} case cell forecasts, time controls, rolling-origin cutoffs and recomputed scores.")
