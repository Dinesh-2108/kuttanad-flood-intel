"""Phase 3 revision: location-based (1 km cell) likelihood of anomalous flood-season inundation.

Changes from the reviewed version are mapped to review findings in CHANGELOG.md. Summary:
- Target: seasonal anomaly (vs same-season 2015-17 reference median) of radar water on
  non-permanent land, in the July-November flood season only, per 1 km cell (F1, F6).
- Radar QC: scenes whose permanent-water pixels are not dark are excluded (F4).
- Inputs: cell and window radar state, basin-mean IMD soil-wetness index (API), a routed
  basin runoff index, bias-corrected basin-mean GEFS forecast rain, terrain and JRC water
  history (F2, review item 1).
- GEFS bias: quantile mapping fitted on 2015-17 only (F5).
- Baselines: climatology, binary and continuous persistence, a no-forecast-rain ablation,
  with paired block-bootstrap significance (F2, F3, F7).
- Leakage controls kept: radar ends >=24 h before issue, IMD only to D-2, thresholds and
  baselines from reference years only, GEFS labelled retrospective reforecast, and a rolling
  origin so each forecast uses only labels observed >=24 h before its issue time.
"""
from pathlib import Path
from datetime import datetime, timedelta, timezone, date
from collections import defaultdict
import csv, json, math
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import rankdata

DATA, OUT = Path("data"), Path("results")
REF_YEARS = (2015, 2016, 2017)          # reference (training) years for thresholds/baselines
TEST_YEARS = (2018, 2019)
SEASON = (7, 11)                         # July..November flood season (label month)
ANOM_T, RATIO_T, BASE_FLOOR = 0.20, 2.0, 0.02
LEADS_EVAL = (24, 48, 72)
LEADS_CASE = (6, 12, 24, 48, 72)
MEMBERS = ("c00", "p01", "p02", "p03", "p04")
CASES = (13, 17, 18, 24)
MAX_PRIOR_AGE_D = 40
API_K, RUNOFF_S = 0.90, 100.0            # soil-wetness memory (per day) and runoff half-saturation (mm)
UH_SHAPE, UH_SCALE = 3.0, 16.0           # gamma unit hydrograph (h): mean 48 h
FULL = ["cell_prior_anomaly", "window_prior_anomaly", "log_api", "log_runoff_index",
        "log_forecast_rain_bc", "low_elevation", "jrc_seasonality"]
VARIANTS = {
    "model": FULL,
    "no_forecast_rain": ["cell_prior_anomaly", "window_prior_anomaly", "log_api", "log_runoff_obs_only",
                         "low_elevation", "jrc_seasonality"],
    "state_and_terrain": ["cell_prior_anomaly", "window_prior_anomaly", "low_elevation", "jrc_seasonality"],
    "continuous_persistence": ["cell_prior_anomaly"],
}

def stamp(t): return t.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
def parse(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))
def load(p):
    with open(p, newline="") as f: return list(csv.DictReader(f))
def write(name, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def in_season(d): return SEASON[0] <= d.month <= SEASON[1]
def doy_gap(a, b):
    x = abs(a.timetuple().tm_yday - b.timetuple().tm_yday); return min(x, 365 - x)

# ---------------------------------------------------------------- radar state and labels
qc = {r["date"]: r for r in load(DATA / "radar-qc.csv")}
cells_geo = json.loads((DATA / "cells.geojson").read_text())["features"]
CELLS = [f["properties"]["cell"] for f in cells_geo if f["properties"]["assessed"]]
static = {f["properties"]["cell"]: f["properties"] for f in cells_geo}
dates = sorted(date.fromisoformat(d) for d in qc)
ok_qc = {d: qc[d.isoformat()]["qc"] == "pass" for d in dates}
observed = {d: parse(qc[d.isoformat()]["acquisition_end_utc"]) for d in dates}
FF = {d: {} for d in dates}; LANDV = {d: {} for d in dates}
for r in load(DATA / "cell-fractions.csv"):
    d = date.fromisoformat(r["date"]); c = int(r["cell"]); v = int(r["land_valid_px"])
    LANDV[d][c] = v
    FF[d][c] = int(r["land_dark_px"]) / v if v else math.nan

def baseline(d):
    """Same-season reference median per cell (other reference years only; QC-passed scenes)."""
    for win in (31, 45, 60):
        pool = [s for s in dates if s.year in REF_YEARS and s.year != d.year and ok_qc[s] and doy_gap(s, d) <= win]
        if len(pool) >= 2: break
    return {c: float(np.nanmedian([FF[s][c] for s in pool])) for c in CELLS}, len(pool), win

BASE = {}; ANOM = {}; EVENT = {}; WIN_ANOM = {}
land_w = {c: static[c]["land_px"] for c in CELLS}
for d in dates:
    b, n, win = baseline(d); BASE[d] = b
    ANOM[d] = {c: FF[d][c] - b[c] for c in CELLS}
    EVENT[d] = {c: int(ANOM[d][c] >= ANOM_T and FF[d][c] >= RATIO_T * max(b[c], BASE_FLOOR)) for c in CELLS}
    wsum = sum(land_w.values())
    WIN_ANOM[d] = sum(ANOM[d][c] * land_w[c] for c in CELLS) / wsum

# ---------------------------------------------------------------- rainfall inputs
imd = {date.fromisoformat(r["date"]): float(r["basin_mm"]) for r in load(DATA / "imd-basin.csv")}
gefs = defaultdict(dict)
for r in load(DATA / "gefs-basin.csv"):
    issue = datetime.strptime(r["init_utc"], "%Y%m%d%H").replace(tzinfo=timezone.utc)
    assert int(r["end_h"]) - int(r["start_h"]) == 6
    gefs[(issue, r["member"])][int(r["end_h"])] = (float(r["basin_mm"]), float(r["point_mm"]))

def build_qm():
    """Quantile map GEFS daily basin totals -> IMD basin totals, reference years only.
    IMD date D covers 03 UTC D-1 to 03 UTC D, which best matches GEFS day k of an init on D-k
    (correlation checked in the reference years; see results/gefs-bias.json)."""
    g, o = [], []
    for (issue, m), v in gefs.items():
        if m != "c00" or issue.year not in REF_YEARS: continue
        for k in (1, 2, 3):
            hs = range(24 * k - 18, 24 * k + 1, 6)
            if all(h in v for h in hs):
                g.append(sum(v[h][0] for h in hs)); o.append(imd[(issue + timedelta(days=k)).date()])
    q = np.linspace(0, 1, 101)
    return np.quantile(g, q), np.quantile(o, q), len(g), float(np.corrcoef(g, o)[0, 1])

QM_G, QM_O, QM_N, QM_R = build_qm()
TOP_RATIO = QM_O[-2] / max(QM_G[-2], 1e-6)

def bias_correct(day_total):
    if day_total <= 0: return 0.0
    if day_total > QM_G[-1]: return day_total * TOP_RATIO
    return float(np.interp(day_total, QM_G, QM_O))

def gamma_uh(hours):
    if hours <= 0: return 0.0
    k, th = UH_SHAPE, UH_SCALE
    return 24 * hours ** (k - 1) * math.exp(-hours / th) / (math.gamma(k) * th ** k)

def rain_features(issue, lead, member):
    valid = issue + timedelta(hours=lead)
    last = issue.date() - timedelta(days=2)
    obs_days = [last - timedelta(days=i) for i in range(60)]
    if any(d not in imd for d in obs_days) or (issue, member) not in gefs: return None
    v = gefs[(issue, member)]
    if any(h not in v for h in range(6, lead + 1, 6)): return None
    end = lambda d: datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=3)
    api_issue = sum(imd[d] * API_K ** ((issue - end(d)).total_seconds() / 86400) for d in obs_days)
    api_valid = sum(imd[d] * API_K ** ((valid - end(d)).total_seconds() / 86400) for d in obs_days)
    c = api_issue / (api_issue + RUNOFF_S)
    q_obs = sum(c * imd[d] * gamma_uh((valid - (end(d) - timedelta(hours=12))).total_seconds() / 3600) for d in obs_days)
    raw, bc, point, q_f = 0.0, 0.0, 0.0, 0.0
    for day in range(math.ceil(lead / 24)):
        hs = [h for h in range(24 * day + 6, min(24 * day + 24, lead) + 1, 6)]
        full = [h for h in range(24 * day + 6, 24 * day + 25, 6)]
        day_total = sum(v[h][0] for h in full if h in v)
        factor = bias_correct(day_total) / day_total if day_total > 0 else 1.0
        for h in hs:
            raw += v[h][0]; point += v[h][1]; inc = v[h][0] * factor; bc += inc
            q_f += c * inc * gamma_uh(lead - (h - 3))
    return {"api_mm": api_issue, "log_api": math.log1p(api_valid), "runoff_coef": c,
            "log_runoff_index": math.log1p(q_obs + q_f), "log_runoff_obs_only": math.log1p(q_obs),
            "forecast_rain_raw_mm": raw, "forecast_rain_bc_mm": bc, "forecast_point_mm": point,
            "log_forecast_rain_bc": math.log1p(bc), "last_IMD_date": last.isoformat()}

def prior_scene(issue):
    eligible = [d for d in dates if ok_qc[d] and observed[d] + timedelta(hours=24) <= issue]
    if not eligible: return None
    p = max(eligible, key=lambda d: observed[d])
    return p if (issue - observed[p]).days <= MAX_PRIOR_AGE_D else None

def design(issue, lead, member):
    rf = rain_features(issue, lead, member); p = prior_scene(issue)
    if rf is None or p is None: return None
    rows = []
    for c in CELLS:
        rows.append(dict(cell=c, cell_prior_anomaly=ANOM[p][c], window_prior_anomaly=WIN_ANOM[p],
                         low_elevation=-static[c]["median_elevation_m"],
                         jrc_seasonality=static[c]["mean_jrc_occurrence"], prior_event=EVENT[p][c], **rf))
    return p, rows

# ---------------------------------------------------------------- model
def fit(X, y, w=None):
    mu = X.mean(0); sd = np.maximum(X.std(0), 1e-6)
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd]); w = np.ones(len(y)) if w is None else w
    def obj(b):
        z = Z @ b
        loss = np.sum(w * (np.logaddexp(0, z) - y * z)) + np.sum(b[1:] ** 2)
        g = Z.T @ (w * (expit(z) - y)); g[1:] += 2 * b[1:]
        return loss, g
    r = minimize(obj, np.zeros(Z.shape[1]), jac=True, method="L-BFGS-B",
                 bounds=[(None, None)] + [(0, None)] * X.shape[1])
    if not r.success: raise ValueError(r.message)
    return mu, sd, r.x

def predict(m, X):
    mu, sd, b = m
    return expit(b[0] + ((X - mu) / sd) @ b[1:])

def matrix(rows, feats): return np.array([[r[f] for f in feats] for r in rows], float)

# Build every labelled sample: each in-season QC-passed label date x lead 24/48/72 x cell.
samples = []
for d in dates:
    if not (ok_qc[d] and in_season(d)): continue
    midnight = datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc)
    for lead in LEADS_EVAL:
        issue = midnight - timedelta(hours=lead)
        res = design(issue, lead, "c00")
        if res is None: continue
        p, rows = res
        for r in rows:
            r.update(label_date=d.isoformat(), observed_utc=stamp(observed[d]), issue_utc=stamp(issue),
                     valid_utc=stamp(midnight), lead_h=lead, prior_radar_utc=stamp(observed[p]),
                     prior_age_days=round((issue - observed[p]).total_seconds() / 86400, 2),
                     observed_fraction=FF[d][r["cell"]], baseline_fraction=BASE[d][r["cell"]],
                     observed_anomaly=ANOM[d][r["cell"]], observed_event=EVENT[d][r["cell"]])
            samples.append(r)

def training_set(cutoff, frozen=False):
    """Labels known at the cutoff: radar acquisition + 24 h <= cutoff (rolling origin)."""
    return [r for r in samples if (int(r["label_date"][:4]) in REF_YEARS if frozen
            else parse(r["observed_utc"]) + timedelta(hours=24) <= cutoff)]

def clim_and_persist(train):
    y = np.array([r["observed_event"] for r in train]); pe = np.array([r["prior_event"] for r in train])
    rate = (y.sum() + 1) / (len(y) + 2)
    per_cell = {}
    for c in CELLS:
        yc = [r["observed_event"] for r in train if r["cell"] == c]
        per_cell[c] = (sum(yc) + 10 * rate) / (len(yc) + 10)
    persist = [float((y[pe == k].sum() + 1) / ((pe == k).sum() + 2)) for k in (0, 1)]
    return per_cell, persist

MODEL_CACHE = {}
def models_for(cutoff, frozen=False):
    key = (cutoff, frozen)
    if key not in MODEL_CACHE:
        train = training_set(cutoff, frozen)
        y = np.array([r["observed_event"] for r in train], float)
        fitted = {name: fit(matrix(train, f), y) for name, f in VARIANTS.items()}
        MODEL_CACHE[key] = (fitted, clim_and_persist(train), len({r["label_date"] for r in train}), int(y.sum()))
    return MODEL_CACHE[key]

def score_rows(rows, cutoff):
    (fitted, (clim, persist), n_dates, n_pos) = models_for(cutoff)
    frozen = models_for(cutoff, True)[0]["model"]
    out = {name: predict(m, matrix(rows, VARIANTS[name])) for name, m in fitted.items()}
    out["frozen_reference_model"] = predict(frozen, matrix(rows, FULL))
    out["climatology"] = np.array([clim[r["cell"]] for r in rows])
    out["binary_persistence"] = np.array([persist[r["prior_event"]] for r in rows])
    return out, n_dates, n_pos

# ---------------------------------------------------------------- held-out evaluation
PREDICTORS = ["model", "no_forecast_rain", "state_and_terrain", "continuous_persistence",
              "frozen_reference_model", "binary_persistence", "climatology"]
held = [r for r in samples if int(r["label_date"][:4]) in TEST_YEARS]
by_issue = defaultdict(list)
for r in held: by_issue[r["issue_utc"]].append(r)
for issue, rows in by_issue.items():
    probs, n_dates, n_pos = score_rows(rows, parse(issue))
    for i, r in enumerate(rows):
        for k in PREDICTORS: r[k + "_p"] = float(probs[k][i])
        r["train_label_dates"] = n_dates; r["train_positive_cells"] = n_pos

def brier(rows, k): return float(np.mean([(r[k + "_p"] - r["observed_event"]) ** 2 for r in rows]))
def auc(rows, k):
    y = np.array([r["observed_event"] for r in rows]); p = np.array([r[k + "_p"] for r in rows])
    pos = y.sum(); neg = len(y) - pos
    if not pos or not neg: return None
    return float((rankdata(p)[y == 1].sum() - pos * (pos + 1) / 2) / (pos * neg))

def block_bootstrap(rows, a, b, block=3, n=4000, seed=812):
    """Paired moving-block bootstrap over label dates of Brier(a) - Brier(b)."""
    by_date = defaultdict(list)
    for r in rows: by_date[r["label_date"]].append(r)
    ds = sorted(by_date)
    da = {d: np.array([(r[a + "_p"] - r["observed_event"]) ** 2 for r in by_date[d]]) for d in ds}
    db = {d: np.array([(r[b + "_p"] - r["observed_event"]) ** 2 for r in by_date[d]]) for d in ds}
    rng = np.random.default_rng(seed); stats = []
    nb = math.ceil(len(ds) / block)
    for _ in range(n):
        starts = rng.integers(0, len(ds) - block + 1, nb)
        pick = [ds[s + j] for s in starts for j in range(block)][: len(ds)]
        num = sum(da[d].sum() - db[d].sum() for d in pick); den = sum(len(da[d]) for d in pick)
        stats.append(num / den)
    stats = np.array(stats); obs = brier(rows, a) - brier(rows, b)
    return {"difference": obs, "ci95": np.quantile(stats, [0.025, 0.975]).tolist(),
            "share_of_resamples_not_better": float(np.mean(stats >= 0))}

def summary(rows):
    out = {"n_cell_forecasts": len(rows), "n_label_dates": len({r["label_date"] for r in rows}),
           "observed_event_rate": float(np.mean([r["observed_event"] for r in rows]))}
    for k in PREDICTORS:
        out[k] = {"brier": brier(rows, k), "auc": auc(rows, k)}
    clim = out["climatology"]["brier"]
    for k in PREDICTORS: out[k]["brier_skill_vs_climatology"] = 1 - out[k]["brier"] / clim
    out["model_minus"] = {k: block_bootstrap(rows, "model", k) for k in PREDICTORS if k != "model"}
    return out

metrics = {"all_test": summary(held)}
for yr in TEST_YEARS:
    metrics[f"test_{yr}"] = summary([r for r in held if r["label_date"].startswith(str(yr))])
for lead in LEADS_EVAL:
    sub = [r for r in held if r["lead_h"] == lead]
    metrics[f"lead_{lead}h"] = {k: {"brier": brier(sub, k), "auc": auc(sub, k)} for k in PREDICTORS}
    metrics[f"lead_{lead}h"]["model_minus_continuous_persistence"] = block_bootstrap(sub, "model", "continuous_persistence")
    metrics[f"lead_{lead}h"]["model_minus_no_forecast_rain"] = block_bootstrap(sub, "model", "no_forecast_rain")

# Window-level view: expected share of assessed land cells in anomalous inundation.
window_rows = []
grp = defaultdict(list)
for r in held: grp[(r["issue_utc"], r["lead_h"])].append(r)
for (issue, lead), rows in sorted(grp.items()):
    w = np.array([land_w[r["cell"]] for r in rows], float); w /= w.sum()
    d = date.fromisoformat(rows[0]["label_date"])
    entry = dict(issue_utc=issue, valid_utc=rows[0]["valid_utc"], lead_h=lead, label_date=d.isoformat(),
                 observed_utc=rows[0]["observed_utc"], window_anomaly=WIN_ANOM[d],
                 observed_share=float(np.dot(w, [r["observed_event"] for r in rows])))
    for k in PREDICTORS: entry[k + "_expected_share"] = float(np.dot(w, [r[k + "_p"] for r in rows]))
    entry.update(forecast_rain_raw_mm=rows[0]["forecast_rain_raw_mm"], forecast_rain_bc_mm=rows[0]["forecast_rain_bc_mm"],
                 api_mm=rows[0]["api_mm"])
    window_rows.append(entry)
metrics["window_expected_share_MAE"] = {k: float(np.mean([abs(e[k + "_expected_share"] - e["observed_share"]) for e in window_rows]))
                                        for k in PREDICTORS}

# ---------------------------------------------------------------- case-study forecasts
case_rows, window_case = [], []
for d in CASES:
    issue = datetime(2018, 8, d, tzinfo=timezone.utc)
    fitted, (clim, persist), n_dates, n_pos = models_for(issue)
    train = training_set(issue); y = np.array([r["observed_event"] for r in train], float)
    Xtr = matrix(train, FULL)
    # Block bootstrap of label dates (blocks of 4) for parameter uncertainty.
    tdates = sorted({r["label_date"] for r in train}); idx_by_date = defaultdict(list)
    for i, r in enumerate(train): idx_by_date[r["label_date"]].append(i)
    rng = np.random.default_rng(812); refits = []
    while len(refits) < 100:
        starts = rng.integers(0, len(tdates) - 3, math.ceil(len(tdates) / 4))
        pick = [tdates[s + j] for s in starts for j in range(4)][: len(tdates)]
        ii = np.concatenate([idx_by_date[t] for t in pick])
        if 0 < y[ii].sum() < len(ii): refits.append(fit(Xtr[ii], y[ii]))
    for lead in LEADS_CASE:
        valid = issue + timedelta(hours=lead)
        member_p, member_rf = [], []
        for m in MEMBERS:
            p, rows = design(issue, lead, m)
            X = matrix(rows, FULL)
            member_p.append(predict(fitted["model"], X)); member_rf.append(rows[0])
            if m == "c00":
                base_rows = rows
                persist_p = predict(fitted["continuous_persistence"], matrix(rows, VARIANTS["continuous_persistence"]))
        P = np.array(member_p)
        refit_p = np.array([predict(rm, matrix(base_rows, FULL)) for rm in refits])
        match = [s for s in dates if abs((observed[s] - valid).total_seconds()) <= 3600]
        for j, r in enumerate(base_rows):
            c = r["cell"]
            row = dict(issue_utc=stamp(issue), valid_utc=stamp(valid), lead_h=lead, cell=c,
                       lon=static[c]["lon"], lat=static[c]["lat"], p_mean=float(P[:, j].mean()),
                       p_member_min=float(P[:, j].min()), p_member_max=float(P[:, j].max()),
                       refit_p10=float(np.quantile(refit_p[:, j], .1)), refit_p90=float(np.quantile(refit_p[:, j], .9)),
                       continuous_persistence_p=float(persist_p[j]), climatology_p=float(clim[c]),
                       prior_radar_utc=stamp(observed[p]), cell_prior_anomaly=r["cell_prior_anomaly"],
                       train_label_dates=n_dates, train_positive_cells=n_pos)
            if match:
                s = match[0]
                row.update(matched_radar_utc=stamp(observed[s]), offset_minutes=round((observed[s] - valid).total_seconds() / 60, 2),
                           observed_anomaly=ANOM[s][c], observed_event=EVENT[s][c])
            else:
                row.update(matched_radar_utc="", offset_minutes="", observed_anomaly="", observed_event="")
            case_rows.append(row)
        w = np.array([land_w[r["cell"]] for r in base_rows], float); w /= w.sum()
        pm = P.mean(0)
        window_case.append(dict(
            issue_utc=stamp(issue), valid_utc=stamp(valid), lead_h=lead, prior_radar_utc=stamp(observed[p]),
            last_IMD_date=member_rf[0]["last_IMD_date"], expected_share=float(w @ pm),
            expected_share_member_min=float(min(w @ x for x in P)), expected_share_member_max=float(max(w @ x for x in P)),
            refit_share_p10=float(np.quantile(refit_p @ w, .1)), refit_share_p90=float(np.quantile(refit_p @ w, .9)),
            cells_p_ge_50=int((pm >= .5).sum()), max_cell_p=float(pm.max()),
            continuous_persistence_share=float(w @ persist_p),
            forecast_rain_raw_mm_mean=float(np.mean([x["forecast_rain_raw_mm"] for x in member_rf])),
            forecast_rain_bc_mm_mean=float(np.mean([x["forecast_rain_bc_mm"] for x in member_rf])),
            forecast_point_mm_mean=float(np.mean([x["forecast_point_mm"] for x in member_rf])),
            observed_share=(float(w @ [EVENT[match[0]][r["cell"]] for r in base_rows]) if match else "")))

# ---------------------------------------------------------------- write
OUT.mkdir(exist_ok=True)
write("held-out-cells.csv", held); write("held-out-window.csv", window_rows)
write("cell-forecasts.csv", case_rows); write("forecasts.csv", window_case)
labels = []
for d in dates:
    b, n, win = baseline(d)
    labels.append(dict(date=d.isoformat(), observed_utc=stamp(observed[d]), qc=qc[d.isoformat()]["qc"],
                       permanent_water_dark_share=qc[d.isoformat()]["permanent_water_dark_share"],
                       in_season=in_season(d), reference_scenes=n, baseline_window_days=win,
                       window_land_fraction=sum(FF[d][c] * land_w[c] for c in CELLS) / sum(land_w.values()),
                       window_anomaly=WIN_ANOM[d], event_cells=sum(EVENT[d].values()), assessed_cells=len(CELLS),
                       role=("reference" if d.year in REF_YEARS else "test") if ok_qc[d] and in_season(d) else
                            ("excluded: radar QC" if not ok_qc[d] else "outside flood season")))
write("labels.csv", labels)

final = models_for(datetime(2018, 8, 13, tzinfo=timezone.utc))[0]["model"]
ref_only = models_for(datetime(2018, 8, 13, tzinfo=timezone.utc), True)[0]["model"]
qm = {"pairs": QM_N, "correlation_daily": QM_R, "top_ratio": TOP_RATIO,
      "quantiles": [0, 50, 75, 90, 95, 99, 100],
      "gefs_mm": [float(QM_G[i]) for i in (0, 50, 75, 90, 95, 99, 100)],
      "imd_mm": [float(QM_O[i]) for i in (0, 50, 75, 90, 95, 99, 100)]}
# Event diagnosis for the 13 Aug 2018 run (GEFS 0-72 h vs IMD dates 14-16 Aug, same 72 h window).
v = gefs[(datetime(2018, 8, 13, tzinfo=timezone.utc), "c00")]
ev = {"gefs_c00_basin_72h_mm": sum(v[h][0] for h in range(6, 73, 6)),
      "gefs_c00_point_72h_mm": sum(v[h][1] for h in range(6, 73, 6)),
      "gefs_c00_basin_72h_bias_corrected_mm": rain_features(datetime(2018, 8, 13, tzinfo=timezone.utc), 72, "c00")["forecast_rain_bc_mm"],
      "imd_basin_14_16_aug_mm": sum(imd[date(2018, 8, d)] for d in (14, 15, 16))}
imd_point = {r["date"]: float(r["upstream_mm"]) for r in load(DATA / "imd-basin.csv")}
ev["imd_point_14_16_aug_mm"] = sum(imd_point[f"2018-08-{d}"] for d in (14, 15, 16))
ens = [sum(gefs[(datetime(2018, 8, 13, tzinfo=timezone.utc), m)][h][0] for h in range(6, 73, 6)) for m in MEMBERS]
ev["gefs_members_basin_72h_mm"] = ens
(OUT / "gefs-bias.json").write_text(json.dumps({"quantile_mapping_reference_2015_2017": qm, "event_13aug2018": ev}, indent=2))

summary_json = {
    "target": {"definition": "cell anomalous inundation: non-permanent radar water fraction >= reference same-season median + 20 pp and >= 2x max(median, 2%)",
               "season_months": SEASON, "reference_years": REF_YEARS, "test_years": TEST_YEARS,
               "anomaly_threshold": ANOM_T, "ratio_threshold": RATIO_T, "assessed_cells": len(CELLS)},
    "qc_failures": [d.isoformat() for d in dates if not ok_qc[d]],
    "features": FULL, "variants": VARIANTS,
    "coefficients_13aug2018_rolling": dict(zip(["intercept"] + FULL, final[2].tolist())),
    "coefficients_reference_only": dict(zip(["intercept"] + FULL, ref_only[2].tolist())),
    "metrics": metrics}
(OUT / "evaluation.json").write_text(json.dumps(summary_json, indent=2, default=float))
print(json.dumps({k: summary_json[k] for k in ("coefficients_13aug2018_rolling", "coefficients_reference_only")}, indent=1))
for k in ("all_test", "test_2018", "test_2019"):
    m = metrics[k]; print(k, m["n_label_dates"], "dates, event rate", round(m["observed_event_rate"], 3))
    for p in PREDICTORS: print(f"   {p:24s} Brier {m[p]['brier']:.4f}  AUC {m[p]['auc'] if m[p]['auc'] is None else round(m[p]['auc'],3)}  BSS {m[p]['brier_skill_vs_climatology']:+.3f}")
    for p, b in m["model_minus"].items(): print(f"   model - {p:22s} {b['difference']:+.4f}  CI {np.round(b['ci95'],4)}  p~{b['share_of_resamples_not_better']:.3f}")
