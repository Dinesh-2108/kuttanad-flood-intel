"""Phase 4 integration: combine the observed (Phase 2 detection, radar cell labels) and
predicted (Phase 3 likelihood) layers into one catalogue, figures and an offline dashboard.

Every predicted product carries issue_utc, valid_utc and lead_h. Observed products carry an
observation time only. Both are labelled with the experimental-status line from the config.
"""
from __future__ import annotations
import base64, csv, io, json
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Patch, Polygon as MplPolygon
from matplotlib.collections import PatchCollection

IST = timezone(timedelta(hours=5, minutes=30))
OBS, PRED, INK, INK2, GRID = "#e8590c", "#2370cd", "#191919", "#666666", "#dddddd"
BLUES = ["#f4f8fd", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
PCMAP = LinearSegmentedColormap.from_list("pred", BLUES)
PBOUNDS = [0, .05, .1, .2, .3, .5, .7, .9, 1.0001]
PNORM = BoundaryNorm(PBOUNDS, PCMAP.N)
# Phase 2 classes: 0 none, 1 potential inundation, 2 frequent/persistent water, 3 other event water
CLASS_RGBA = {1: (232, 89, 12, 230), 2: (73, 80, 87, 200), 3: (255, 192, 120, 200)}
CLASS_LABEL = {1: "Potential inundation (new vs dry season)", 2: "Frequent or persistent water",
               3: "Other event water, change uncertain"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})


def rows(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def ist(s):
    return t(s).astimezone(IST).strftime("%d %b %Y %H:%M IST") if s else ""


def write_csv(p, recs):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(recs[0]), lineterminator="\n")
        w.writeheader(); w.writerows(recs)


def b64(p):
    return base64.b64encode(Path(p).read_bytes()).decode()


class Inputs:
    def __init__(self, det: Path, pred: Path):
        self.det, self.pred = det, pred
        self.area = json.loads((pred / "data/study-area.geojson").read_text())["geometry"]["coordinates"][0]
        self.cells = {f["properties"]["cell"]: f for f in json.loads((pred / "data/cells.geojson").read_text())["features"]}
        self.assessed = {c for c, f in self.cells.items() if f["properties"]["assessed"]}
        self.cf = rows(pred / "results/cell-forecasts.csv")
        self.wf = rows(pred / "results/forecasts.csv")
        self.labels = rows(pred / "results/labels.csv")
        self.imd = rows(pred / "data/imd-basin.csv")
        self.ev = json.loads((pred / "results/evaluation.json").read_text())
        self.summary = json.loads((det / "results/summary.json").read_text())
        self.sources = json.loads((det / "sources.json").read_text())
        held = rows(pred / "results/held-out-cells.csv")
        self.obs_cells = {}   # label_date -> {cell: (anomaly, event)}
        self.obs_time = {}
        for r in held:
            if r["lead_h"] == "24":
                self.obs_cells.setdefault(r["label_date"], {})[int(r["cell"])] = (float(r["observed_anomaly"]), int(r["observed_event"]))
                self.obs_time[r["label_date"]] = r["observed_utc"]
        self.obs_share = {r["label_date"]: float(r["observed_share"]) for r in rows(pred / "results/held-out-window.csv") if r["lead_h"] == "24"}


def detection_overlay(det: Path, name: str, out_png: Path, palette):
    """Reproject a Phase 2 categorical raster (EPSG:32643) to EPSG:4326 and write an RGBA PNG.
    Returns lon/lat bounds so the PNG can be placed exactly on a lon/lat plot."""
    with rasterio.open(det / "results" / name) as src:
        tr, w, h = calculate_default_transform(src.crs, "EPSG:4326", src.width, src.height, *src.bounds)
        dst = np.full((h, w), 255, np.uint8)
        reproject(rasterio.band(src, 1), dst, dst_transform=tr, dst_crs="EPSG:4326", resampling=Resampling.nearest,
                  src_nodata=src.nodata if src.nodata is not None else 255, dst_nodata=255)
    rgba = np.zeros((h, w, 4), np.uint8)
    for code, col in palette.items():
        rgba[dst == code] = col
    plt.imsave(out_png, rgba)
    west, north = tr.c, tr.f
    return dict(west=west, east=west + tr.a * w, north=north, south=north + tr.e * h), dst, rgba


def draw_cells(ax, inp, values, outline=None, cmap=PCMAP, norm=PNORM):
    patches, vals = [], []
    for c in sorted(inp.cells):
        patches.append(MplPolygon(inp.cells[c]["geometry"]["coordinates"][0], closed=True))
        vals.append(values.get(c, np.nan) if c in inp.assessed else np.nan)
    vals = np.array(vals, float)
    pc = PatchCollection(patches, cmap=cmap, norm=norm, edgecolor="white", linewidth=0.6)
    pc.set_array(np.ma.masked_invalid(vals)); ax.add_collection(pc)
    na = [p for p, v in zip(patches, vals) if np.isnan(v)]
    ax.add_collection(PatchCollection(na, facecolor="#eeeeee", edgecolor="white", linewidth=0.6, hatch="////"))
    if outline:
        sel = [MplPolygon(inp.cells[c]["geometry"]["coordinates"][0], closed=True) for c in outline]
        ax.add_collection(PatchCollection(sel, facecolor="none", edgecolor=OBS, linewidth=1.6))
    frame(ax, inp)
    return pc


def frame(ax, inp):
    xs, ys = zip(*inp.area)
    ax.plot(xs, ys, color=INK, lw=1)
    ax.set_xlim(76.315, 76.425); ax.set_ylim(9.415, 9.505); ax.set_aspect(1 / np.cos(np.radians(9.46)))
    ax.set_xticks([76.33, 76.37, 76.41]); ax.set_yticks([9.43, 9.46, 9.49]); ax.tick_params(labelsize=7)


def banner(fig, label):
    fig.text(0.5, 0.005, label, ha="center", va="bottom", fontsize=8, color="#a61e4d", weight="bold")


def run(cfg: dict, root: Path):
    det, pred = root / cfg["paths"]["detection"], root / cfg["paths"]["prediction"]
    out = root / cfg["paths"]["outputs"]; figs = out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    label = cfg["demo"]["label"]
    hi_issue, hi_lead = cfg["demo"]["highlight_issue_utc"], int(cfg["demo"]["highlight_lead_h"])
    cut = float(cfg["demo"]["probability_cutoff"])
    inp = Inputs(det, pred)
    issues = sorted({r["issue_utc"] for r in inp.cf}); leads = sorted({int(r["lead_h"]) for r in inp.cf})
    assert hi_issue in issues and hi_lead in leads, "highlight cycle/lead not in the forecast set"

    # ---------- observed layers -------------------------------------------------------------
    ext_bounds, ext, _ = detection_overlay(det, "flood-extent.tif", out / "observed_flood_extent_wgs84.png", CLASS_RGBA)
    fol_bounds, _, _ = detection_overlay(det, "follow-up.tif", out / "observed_followup_27aug_wgs84.png",
                                         {1: (232, 89, 12, 230), 0: (134, 142, 150, 160)})
    s1 = sorted({(s["acquired"], s["id"]) for s in inp.sources if s["collection"] == "sentinel-1-rtc"})
    s2 = sorted({(s["acquired"], s["id"]) for s in inp.sources if s["collection"] == "sentinel-2-l2a"})
    cand_km2 = next(c["km2"] for c in inp.summary["classes"] if c["code"] == 1)

    cat = []
    def add(**k):
        base = dict(layer_id="", layer_type="", product="", file="", observation_utc="", issue_utc="", valid_utc="",
                    lead_h="", valid_ist="", source="", status=label)
        base.update(k); cat.append(base)
    event_s1 = [a for a, _ in s1 if a.startswith("2018-08-21")][0]
    add(layer_id="OBS-DET-EXTENT", layer_type="OBSERVED", product="Sentinel-1 flood extent classes (10 m), event pass 21 Aug 2018 vs dry-season baseline",
        file="detection/results/flood-extent.tif", observation_utc=event_s1, source="Phase 2 detect.py; S1 RTC (Planetary Computer)")
    add(layer_id="OBS-DET-CANDIDATE", layer_type="OBSERVED", product=f"Binary potential inundation ({cand_km2:.2f} km2)",
        file="detection/results/potential-inundation.tif", observation_utc=event_s1, source="Phase 2 detect.py")
    add(layer_id="OBS-DET-FOLLOWUP", layer_type="OBSERVED", product="Candidates retaining water signal on 27 Aug 2018 (S1B)",
        file="detection/results/follow-up.tif", observation_utc=[a for a, _ in s1 if a.startswith("2018-08-27")][0], source="Phase 2 detect.py")
    add(layer_id="OBS-OPT-COMPARE", layer_type="OBSERVED", product="Sentinel-2 MNDWI cross-check (20 m), 22 Aug 2018",
        file="detection/results/optical-comparison.tif", observation_utc=[a for a, _ in s2 if a.startswith("2018-08-22")][0], source="Phase 2 detect.py; S2 L2A")
    for d in sorted(inp.obs_cells):
        add(layer_id=f"OBS-CELL-{d}", layer_type="OBSERVED", product="Radar cell anomalous-inundation label (1 km, 80 cells)",
            file="outputs/observed_cells.geojson", observation_utc=inp.obs_time[d], source="Phase 3 labels (S1 RTC, seasonal anomaly)")
    for r in inp.wf:
        add(layer_id=f"PRED-{r['issue_utc'][:13]}-{int(r['lead_h']):02d}h", layer_type="PREDICTED",
            product="Cell flood likelihood (1 km, 80 cells), experimental", file="outputs/predicted_cells.geojson",
            issue_utc=r["issue_utc"], valid_utc=r["valid_utc"], lead_h=r["lead_h"], valid_ist=ist(r["valid_utc"]),
            source="Phase 3 forecast.py; GEFSv12 reforecast + IMD + S1 state")
    write_csv(out / "layer_catalogue.csv", cat)

    # observed cells geojson (one feature per date x cell)
    feats = []
    for d, cells in sorted(inp.obs_cells.items()):
        for c, (a, e) in sorted(cells.items()):
            feats.append({"type": "Feature", "geometry": inp.cells[c]["geometry"],
                          "properties": {"layer_type": "OBSERVED", "observation_utc": inp.obs_time[d], "cell": c,
                                         "observed_anomaly": round(a, 4), "observed_event": e, "status": label}})
    (out / "observed_cells.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    feats = []
    for r in inp.cf:
        c = int(r["cell"])
        feats.append({"type": "Feature", "geometry": inp.cells[c]["geometry"],
                      "properties": {"layer_type": "PREDICTED", "issue_utc": r["issue_utc"], "valid_utc": r["valid_utc"],
                                     "lead_h": int(r["lead_h"]), "cell": c, "p_mean": round(float(r["p_mean"]), 5),
                                     "p_member_min": round(float(r["p_member_min"]), 5), "p_member_max": round(float(r["p_member_max"]), 5),
                                     "refit_p10": round(float(r["refit_p10"]), 5), "refit_p90": round(float(r["refit_p90"]), 5),
                                     "prior_radar_utc": r["prior_radar_utc"], "status": label}})
    (out / "predicted_cells.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}))

    # window-level prediction table with issue/valid in UTC and IST
    wrows = []
    for r in inp.wf:
        wrows.append(dict(layer_type="PREDICTED", issue_utc=r["issue_utc"], issue_ist=ist(r["issue_utc"]), valid_utc=r["valid_utc"],
                          valid_ist=ist(r["valid_utc"]), lead_h=r["lead_h"], latest_radar_used_utc=r["prior_radar_utc"],
                          last_observed_rain_date=r["last_IMD_date"], expected_share_of_cells=round(float(r["expected_share"]), 4),
                          member_min=round(float(r["expected_share_member_min"]), 4), member_max=round(float(r["expected_share_member_max"]), 4),
                          refit_p10=round(float(r["refit_share_p10"]), 4), refit_p90=round(float(r["refit_share_p90"]), 4),
                          cells_p_ge_50=r["cells_p_ge_50"], persistence_share=round(float(r["continuous_persistence_share"]), 4),
                          gefs_rain_bc_mm=round(float(r["forecast_rain_bc_mm_mean"]), 1),
                          observed_share_at_valid=(round(float(r["observed_share"]), 4) if r["observed_share"] else "no radar"),
                          status=label))
    write_csv(out / "predictions_window.csv", wrows)

    # ---------- figures ---------------------------------------------------------------------
    paths = {}
    # 1 study area
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.6), gridspec_kw=dict(width_ratios=[1, 1.25]))
    with rasterio.open(pred / "data/occurrence.tif") as src:
        occ = src.read(1).astype(float); occ[occ > 100] = np.nan
        tr0, w0, h0 = calculate_default_transform(src.crs, "EPSG:4326", src.width, src.height, *src.bounds)
        occ4 = np.full((h0, w0), np.nan)
        reproject(occ, occ4, src_transform=src.transform, src_crs=src.crs, dst_transform=tr0, dst_crs="EPSG:4326",
                  resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
    im0 = ax[0].imshow(occ4, extent=(tr0.c, tr0.c + tr0.a * w0, tr0.f + tr0.e * h0, tr0.f), cmap="Blues", vmin=0, vmax=100)
    plt.colorbar(im0, ax=ax[0], shrink=0.75, label="JRC water occurrence 1984–2015 (%)")
    frame(ax[0], inp)
    ax[0].set_title("Kuttanad, Alappuzha district, Kerala (9.46° N, 76.37° E)\nVembanad lake edge (west), paddy polders (east)", loc="left", fontsize=9)
    with rasterio.open(pred / "data/elevation.tif") as src:
        el = src.read(1, masked=True).astype(float).filled(np.nan)
        tr, w, h = calculate_default_transform(src.crs, "EPSG:4326", src.width, src.height, *src.bounds)
        dem = np.full((h, w), np.nan)
        reproject(el, dem, src_transform=src.transform, src_crs=src.crs, dst_transform=tr, dst_crs="EPSG:4326",
                  resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
    im = ax[1].imshow(dem, extent=(tr.c, tr.c + tr.a * w, tr.f + tr.e * h, tr.f), cmap="Greys", vmin=-3, vmax=8)
    plt.colorbar(im, ax=ax[1], shrink=0.75, label="GLO-30 elevation (m)")
    for c, f in inp.cells.items():
        ax[1].add_patch(MplPolygon(f["geometry"]["coordinates"][0], closed=True, fc="none",
                                   ec=(PRED if c in inp.assessed else "#adb5bd"), lw=0.7 if c in inp.assessed else 0.4))
    frame(ax[1], inp)
    ax[1].set_title("Study window, 80 assessed 1 km forecast cells (blue)", loc="left", fontsize=10)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); banner(fig, label)
    paths["study"] = figs / "01_study_area.png"; fig.savefig(paths["study"], dpi=150); plt.close(fig)

    # 2 inputs + timeline (two panels, shared time axis, no dual axis)
    d0, d1 = datetime(2018, 7, 1, tzinfo=timezone.utc), datetime(2018, 9, 30, tzinfo=timezone.utc)
    fig, ax = plt.subplots(2, 1, figsize=(10, 5.6), sharex=True, gridspec_kw=dict(height_ratios=[1, 1.4]))
    rd = [(datetime.fromisoformat(r["date"]).replace(tzinfo=timezone.utc), float(r["basin_mm"])) for r in inp.imd]
    rd = [(d, v) for d, v in rd if d0 <= d <= d1]
    ax[0].bar([d - timedelta(hours=12) for d, _ in rd], [v for _, v in rd], width=0.8, color="#868e96")
    ax[0].set_ylabel("IMD basin rain\n(mm/day, observed)")
    ax[0].set_title("Inputs: observed rainfall, radar passes and forecast cycles (UTC)", loc="left", fontsize=10)
    for r in inp.labels:
        d = t(r["observed_utc"])
        if d0 <= d <= d1:
            ax[1].axvline(d, color=OBS if r["qc"] == "pass" else "#c92a2a", lw=0.8, ls="-" if r["qc"] == "pass" else ":")
    od = sorted((t(inp.obs_time[d]), inp.obs_share[d]) for d in inp.obs_share if d0 <= t(inp.obs_time[d]) <= d1)
    ax[1].plot(*zip(*od), color=OBS, marker="s", ms=6, lw=2, label="OBSERVED share of cells in anomalous inundation (radar)")
    for k, iss in enumerate(issues):
        sub = sorted((t(r["valid_utc"]), float(r["expected_share"])) for r in inp.wf if r["issue_utc"] == iss)
        ax[1].plot([t(iss)] + [s[0] for s in sub], [sub[0][1]] + [s[1] for s in sub], color=PRED, lw=2, marker="o", ms=4,
                   label="PREDICTED expected share, +6 to +72 h (experimental)" if k == 0 else None)
        ax[1].plot(t(iss), sub[0][1], marker="v", color=INK, ms=7, ls="none", label="Forecast issue time" if k == 0 else None)
    ax[1].plot([], [], color=OBS, lw=0.8, label="Radar pass (QC pass)"); ax[1].plot([], [], color="#c92a2a", lw=0.8, ls=":", label="Radar pass (QC fail, not used)")
    ax[1].set_ylabel("Share of 80 cells"); ax[1].set_ylim(0, 0.8); ax[1].legend(fontsize=7, loc="upper right", frameon=False)
    for a in ax: a.grid(axis="y", color=GRID, lw=0.5); a.spines[["top", "right"]].set_visible(False)
    ax[1].set_xlim(d0, d1); fig.autofmt_xdate()
    fig.tight_layout(rect=(0, 0.03, 1, 1)); banner(fig, label)
    paths["timeline"] = figs / "02_inputs_timeline.png"; fig.savefig(paths["timeline"], dpi=150); plt.close(fig)

    # 3 observed layers
    fig, ax = plt.subplots(1, 3, figsize=(12, 4.4))
    ax[0].imshow(plt.imread(out / "observed_flood_extent_wgs84.png"), extent=(ext_bounds["west"], ext_bounds["east"], ext_bounds["south"], ext_bounds["north"]))
    frame(ax[0], inp); ax[0].set_title(f"OBSERVED · S1 flood classes\nobs {ist(event_s1)}", loc="left", fontsize=9, color=OBS)
    ax[0].legend(handles=[Patch(color=np.array(CLASS_RGBA[k][:3]) / 255, label=CLASS_LABEL[k]) for k in (1, 2, 3)], fontsize=6, loc="lower left", framealpha=0.9)
    for a, d in zip(ax[1:], ["2018-08-21", "2018-08-27"]):
        vals = {c: v[0] for c, v in inp.obs_cells[d].items()}
        draw_cells(a, inp, vals, outline=[c for c, v in inp.obs_cells[d].items() if v[1]],
                   cmap=LinearSegmentedColormap.from_list("o", ["#fff4e6", "#ffa94d", "#e8590c", "#a33a08"]), norm=plt.Normalize(0, 0.8))
        a.set_title(f"OBSERVED · radar cell anomaly\nobs {ist(inp.obs_time[d])}", loc="left", fontsize=9, color=OBS)
    ax[2].set_xlabel("outline = observed event cell (≥ 20 pp, ≥ 2× seasonal median)", fontsize=7)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); banner(fig, label)
    paths["observed"] = figs / "03_observed_layers.png"; fig.savefig(paths["observed"], dpi=150); plt.close(fig)

    # 4 predicted layers: highlight cycle, all leads
    fig, ax = plt.subplots(1, len(leads), figsize=(14, 3.6))
    for a, L in zip(ax, leads):
        rr = [r for r in inp.cf if r["issue_utc"] == hi_issue and int(r["lead_h"]) == L]
        pc = draw_cells(a, inp, {int(r["cell"]): float(r["p_mean"]) for r in rr})
        a.set_title(f"PREDICTED +{L} h\nissue {hi_issue[:16].replace('T', ' ')} UTC\nvalid {rr[0]['valid_utc'][:16].replace('T', ' ')} UTC",
                    loc="left", fontsize=8, color=PRED)
    fig.colorbar(pc, ax=ax, shrink=0.8, label="P(anomalous inundation)", ticks=PBOUNDS[:-1] + [1])
    banner(fig, label)
    paths["predicted"] = figs / "04_predicted_layers.png"; fig.savefig(paths["predicted"], dpi=150, bbox_inches="tight"); plt.close(fig)

    # 5 observed vs predicted on the two verified cycles
    verified = sorted({(r["issue_utc"], r["valid_utc"], r["matched_radar_utc"]) for r in inp.cf if r["matched_radar_utc"]})
    fig, ax = plt.subplots(len(verified), 2, figsize=(10, 4.6 * len(verified)), layout="constrained")
    cvall = rows(pred / "results/case-verification.csv")
    for i, (iss, val, obs_t) in enumerate(verified):
        rr = [r for r in inp.cf if r["issue_utc"] == iss and r["valid_utc"] == val]
        pc = draw_cells(ax[i, 0], inp, {int(r["cell"]): float(r["p_mean"]) for r in rr})
        ax[i, 0].set_title(f"PREDICTED (experimental) · lead +{rr[0]['lead_h']} h\nissue {iss[:16].replace('T', ' ')} UTC ({ist(iss)})\nvalid {val[:16].replace('T', ' ')} UTC ({ist(val)})",
                           loc="left", fontsize=8, color=PRED)
        d = obs_t[:10]
        draw_cells(ax[i, 1], inp, {c: float(v[1]) for c, v in inp.obs_cells[d].items()},
                   cmap=ListedColormap(["#f8f9fa", OBS]), norm=BoundaryNorm([0, .5, 1.5], 2))
        cv = {x["predictor"]: x for x in cvall if x["valid_utc"] == val}; m = cv["model"]
        ax[i, 1].set_title(f"OBSERVED · radar event cells: {m['observed_event_cells']} of 80\nobs {obs_t[:16].replace('T', ' ')} UTC ({ist(obs_t)})\n(Sentinel-1 pass {float(m['offset_minutes']):.0f} min after valid time)",
                           loc="left", fontsize=8, color=OBS)
        ax[i, 1].set_xlabel(f"Model Brier {float(m['brier']):.2f} vs persistence {float(cv['continuous_persistence']['brier']):.2f} · cell AUC {float(m['auc']):.2f} · "
                            f"at p ≥ 0.5: {m['hits_at_0_5']} hits, {m['false_alarms_at_0_5']} false alarms", fontsize=7)
    fig.colorbar(pc, ax=ax[:, 0], shrink=0.5, location="left", label="P(anomalous inundation)")
    banner(fig, label)
    paths["compare"] = figs / "05_observed_vs_predicted.png"; fig.savefig(paths["compare"], dpi=150, bbox_inches="tight"); plt.close(fig)

    # 6 skill summary
    m = inp.ev["metrics"]["all_test"]; mm = m["model_minus"]
    names = [("model", "Multivariate model"), ("no_forecast_rain", "No forecast rain"), ("state_and_terrain", "Radar state + terrain"),
             ("continuous_persistence", "Continuous persistence"), ("binary_persistence", "Binary persistence"),
             ("frozen_reference_model", "Model, 2015–17 fit only"), ("climatology", "Climatology")]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ys = np.arange(len(names))[::-1]
    ax.barh(ys, [m[k]["brier"] for k, _ in names], color=[PRED if k == "model" else "#adb5bd" for k, _ in names], height=0.6)
    for y, (k, n) in zip(ys, names):
        ci = mm.get(k, {}).get("ci95")
        txt = f"{m[k]['brier']:.3f}" + (f"   model − this: {mm[k]['difference']:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "")
        ax.text(m[k]["brier"] + 0.002, y, txt, va="center", fontsize=7)
    ax.set_yticks(ys, [n for _, n in names]); ax.set_xlim(0, 0.24); ax.set_xlabel("Brier score, held-out 2018+2019 cells (lower is better)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Held-out skill: beats climatology; ties persistence (CI spans 0)", loc="left", fontsize=10)
    fig.tight_layout(rect=(0, 0.04, 1, 1)); banner(fig, label)
    paths["skill"] = figs / "06_skill_summary.png"; fig.savefig(paths["skill"], dpi=150); plt.close(fig)

    # ---------- dashboard -------------------------------------------------------------------
    pdata = {}
    for r in inp.cf:
        pdata.setdefault(f"{r['issue_utc']}|{r['lead_h']}", {})[r["cell"]] = round(float(r["p_mean"]), 4)
    odata = {inp.obs_time[d]: {str(c): v[1] for c, v in cs.items()} for d, cs in inp.obs_cells.items()
             if d.startswith("2018-07") or d.startswith("2018-08") or d.startswith("2018-09")}
    geom = {str(c): f["geometry"]["coordinates"][0] for c, f in inp.cells.items() if c in inp.assessed}
    meta = {f"{r['issue_utc']}|{r['lead_h']}": dict(valid=r["valid_utc"], valid_ist=r["valid_ist"], issue_ist=r["issue_ist"], share=r["expected_share_of_cells"],
                                                     prior=r["latest_radar_used_utc"], obs=r["observed_share_at_valid"]) for r in wrows}
    run_log = (out / "run_log.txt").read_text()[-6000:] if (out / "run_log.txt").exists() else "(run_demo.py writes the execution log here)"
    html = DASHBOARD.format(
        label=escape(label), cand=f"{cand_km2:.2f}", ev=json.dumps(ext_bounds), extent_png=b64(out / "observed_flood_extent_wgs84.png"),
        study=b64(paths["study"]), timeline=b64(paths["timeline"]), observed=b64(paths["observed"]), compare=b64(paths["compare"]), skill=b64(paths["skill"]),
        pdata=json.dumps(pdata), odata=json.dumps(odata), geom=json.dumps(geom), meta=json.dumps(meta), area=json.dumps(inp.area),
        issues=json.dumps(issues), leads=json.dumps(leads), hi_issue=hi_issue, hi_lead=hi_lead, cut=cut,
        table="".join(f"<tr><td>{escape(r['issue_utc'])}<br><small>{escape(r['issue_ist'])}</small></td><td>+{r['lead_h']} h</td>"
                      f"<td>{escape(r['valid_utc'])}<br><small>{escape(r['valid_ist'])}</small></td><td>{r['expected_share_of_cells']:.1%}</td>"
                      f"<td>{r['member_min']:.1%}–{r['member_max']:.1%}</td><td>{r['persistence_share']:.1%}</td>"
                      f"<td>{r['observed_share_at_valid'] if isinstance(r['observed_share_at_valid'], str) else format(r['observed_share_at_valid'], '.1%')}</td></tr>" for r in wrows),
        steps="".join(f"<li>{escape(s)}</li>" for s in STEPS), log=escape(run_log))
    (out / "dashboard.html").write_text(html, encoding="utf-8")
    summary = dict(status=label, observed_layers=sum(c["layer_type"] == "OBSERVED" for c in cat), predicted_layers=sum(c["layer_type"] == "PREDICTED" for c in cat),
                   predicted_cell_rows=len(inp.cf), forecast_cycles=issues, leads_h=leads, detection_candidate_km2=cand_km2,
                   held_out_brier=dict(model=m["model"]["brier"], persistence=m["continuous_persistence"]["brier"], climatology=m["climatology"]["brier"]),
                   model_minus_persistence_ci95=mm["continuous_persistence"]["ci95"], figures=[str(p.relative_to(root)) for p in paths.values()])
    (out / "run_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def check(cfg: dict, root: Path):
    """Integrated time and labelling checks on the Phase 4 outputs."""
    out = root / cfg["paths"]["outputs"]; label = cfg["demo"]["label"]
    cat = rows(out / "layer_catalogue.csv")
    for c in cat:
        assert c["status"] == label, c["layer_id"]
        if c["layer_type"] == "OBSERVED":
            assert c["observation_utc"] and not c["issue_utc"] and not c["valid_utc"], c["layer_id"]
        else:
            assert c["layer_type"] == "PREDICTED" and not c["observation_utc"], c["layer_id"]
            assert t(c["valid_utc"]) - t(c["issue_utc"]) == timedelta(hours=int(c["lead_h"])), c["layer_id"]
    for r in rows(out / "predictions_window.csv"):
        assert t(r["valid_utc"]) - t(r["issue_utc"]) == timedelta(hours=int(r["lead_h"]))
        assert t(r["latest_radar_used_utc"]) <= t(r["issue_utc"]) - timedelta(hours=24), "radar newer than issue - 24 h"
        assert datetime.fromisoformat(r["last_observed_rain_date"]).date() <= (t(r["issue_utc"]) - timedelta(days=2)).date(), "rain after D-2"
    pg = json.loads((out / "predicted_cells.geojson").read_text())["features"]
    og = json.loads((out / "observed_cells.geojson").read_text())["features"]
    assert all(f["properties"]["layer_type"] == "PREDICTED" and f["properties"]["issue_utc"] and f["properties"]["valid_utc"] for f in pg)
    assert all(f["properties"]["layer_type"] == "OBSERVED" and "issue_utc" not in f["properties"] for f in og)
    assert all(0 <= f["properties"]["p_mean"] <= 1 for f in pg)
    html = (out / "dashboard.html").read_text(encoding="utf-8")
    assert label in html and "OBSERVED" in html and "PREDICTED" in html
    n_obs = sum(c["layer_type"] == "OBSERVED" for c in cat); n_pred = len(cat) - n_obs
    return f"Passed: {n_obs} observed layers (observation time only), {n_pred} predicted layers (issue/valid/lead consistent), {len(pg)} predicted cell rows, {len(og)} observed cell rows, time controls, labels."


STEPS = [
    "Study area: Kuttanad window 76.32–76.42° E, 9.42–9.50° N (97 km²), 80 assessed 1 km cells.",
    "Data checks: Phase 1 verify.mjs (study area, scenes, rainfall, catchments, hashes; needs Node.js) and SHA256SUMS snapshots in detection/ and prediction/.",
    "Detection (Phase 2): Sentinel-1 dual-band darkness vs dry-season baseline → flood-extent.tif; Sentinel-2 MNDWI cross-check.",
    "Detection check: verify.py rebuilds the class rules, areas and agreement.",
    "Prediction (Phase 3): radar cell tables + QC → rolling-origin logistic model with IMD, API, runoff index, bias-corrected GEFS, terrain.",
    "Prediction check: verify.py re-checks time controls, rolling-origin cut-offs and scores for every row.",
    "Integration (Phase 4): layer catalogue, observed vs predicted figures, this dashboard; integrated time/label checks.",
]

DASHBOARD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kuttanad flood intelligence · Phase 4 demo</title>
<style>
body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;color:#191919;background:#fafafa;line-height:1.45}}
header{{background:#191919;color:#fff;padding:18px 28px}} header h1{{margin:0;font-size:22px}} header p{{margin:4px 0 0;color:#ccc}}
.warn{{background:#fff0f6;border-bottom:2px solid #a61e4d;color:#a61e4d;font-weight:600;padding:10px 28px}}
main{{max-width:1180px;margin:auto;padding:8px 28px 40px}} section{{background:#fff;border:1px solid #e5e5e5;border-radius:8px;padding:16px 20px;margin:18px 0}}
h2{{font-size:17px;margin:0 0 10px}} img{{max-width:100%}} .tag{{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;font-weight:700;color:#fff}}
.obs{{background:#e8590c}} .pred{{background:#2370cd}} table{{border-collapse:collapse;width:100%;font-size:13px}} td,th{{border-bottom:1px solid #eee;padding:5px 6px;text-align:left;vertical-align:top}}
th{{background:#f5f5f5}} small{{color:#666}} .row{{display:flex;gap:18px;flex-wrap:wrap}} .col{{flex:1;min-width:330px}} svg{{background:#fff;border:1px solid #eee}}
select,label{{font-size:14px;margin-right:10px}} .meta{{font-size:13px;background:#f5f8fd;border-left:3px solid #2370cd;padding:6px 10px;margin:8px 0}}
.ometa{{font-size:13px;background:#fff7f0;border-left:3px solid #e8590c;padding:6px 10px;margin:8px 0}} pre{{background:#111;color:#ddd;padding:10px;font-size:11px;max-height:260px;overflow:auto}}
#tip{{position:fixed;pointer-events:none;background:#191919;color:#fff;font-size:12px;padding:4px 7px;border-radius:4px;display:none}}
</style></head><body>
<header><h1>Kuttanad flood intelligence · integrated detection + 72 h likelihood</h1><p>Kerala, India · August 2018 floods · open data only · Phase 4 demonstration</p></header>
<div class="warn">⚠ {label}. Retrospective reforecast (GEFSv12) for method review; not issued in real time and not for operational use.</div>
<main>
<section><h2>1 · Study area</h2><img src="data:image/png;base64,{study}" alt="Study area map"></section>
<section><h2>2 · Inputs and timeline</h2><p><span class="tag obs">OBSERVED</span> Sentinel-1 RTC radar (125 dates 2015–2019), Sentinel-2 L2A, IMD gridded rain (basin mean, to D−2), JRC water history, GLO-30 DEM.
<span class="tag pred">PREDICTED</span> NOAA GEFSv12 reforecast rain (5 members) feeds the experimental likelihood model.</p><img src="data:image/png;base64,{timeline}" alt="Input timeline"></section>
<section><h2>3 · Execution steps</h2><ol>{steps}</ol><details><summary>Execution log of the last run</summary><pre>{log}</pre></details></section>
<section><h2>4 · Explore observed and predicted layers</h2>
<label>Forecast issue (UTC) <select id="iss"></select></label><label>Lead <select id="lead"></select></label>
<label>Observed radar pass <select id="obs"></select></label><label><input type="checkbox" id="ext" checked> show S1 detection extent (21 Aug)</label>
<div class="row"><div class="col"><span class="tag pred">PREDICTED · experimental</span><div class="meta" id="pm"></div><svg id="psvg" viewBox="0 0 520 431" width="100%"></svg><div style="font-size:12px;margin-top:4px">P: <span style="display:inline-block;width:34px;background:#f4f8fd;color:#191919;text-align:center">0</span><span style="display:inline-block;width:34px;background:#cce3fd;color:#191919;text-align:center">5%</span><span style="display:inline-block;width:34px;background:#9dc8f7;color:#191919;text-align:center">10%</span><span style="display:inline-block;width:34px;background:#6aabf1;color:#191919;text-align:center">20%</span><span style="display:inline-block;width:34px;background:#338ced;color:#191919;text-align:center">30%</span><span style="display:inline-block;width:34px;background:#2370cd;color:#fff;text-align:center">50%</span><span style="display:inline-block;width:34px;background:#1757ac;color:#fff;text-align:center">70%</span><span style="display:inline-block;width:34px;background:#0e3d7e;color:#fff;text-align:center">90%</span></div></div>
<div class="col"><span class="tag obs">OBSERVED</span><div class="ometa" id="om"></div><svg id="osvg" viewBox="0 0 520 431" width="100%"></svg></div></div>
<p><small>Left: per-cell probability of radar-visible anomalous inundation (blue scale; bold outline = p ≥ {cut}). Right: observed radar event cells (thick dark-orange outline) at the chosen pass, over the Phase 2 detection classes. Hatched/grey = not assessed. Times in UTC; IST = UTC+5:30.</small></p></section>
<section><h2>5 · Observed layers (Phase 2 detection)</h2><p>Potential inundation on 21 Aug 2018: <b>{cand} km²</b> of the 97 km² window (sensitivity 16.7–22.6 km²). Cross-sensor agreement with Sentinel-2: P 0.81, R 0.60, F1 0.69.</p><img src="data:image/png;base64,{observed}" alt="Observed layers"></section>
<section><h2>6 · Predicted vs later observation (verified cycles)</h2><img src="data:image/png;base64,{compare}" alt="Observed vs predicted"></section>
<section><h2>7 · All forecasts: issue time, valid time, lead</h2><table><tr><th>Issue (UTC / IST)</th><th>Lead</th><th>Valid (UTC / IST)</th><th>Expected share of cells</th><th>GEFS member range</th><th>Persistence</th><th>Observed at valid</th></tr>{table}</table></section>
<section><h2>8 · Skill and honest limits</h2><img src="data:image/png;base64,{skill}" alt="Skill summary"><ul>
<li>The model beats climatology but <b>ties continuous persistence</b> (model − persistence Brier +0.009, 95% CI −0.019 to +0.047). Forecast rain gets almost no weight.</li>
<li>GEFS under-forecast the event basin rain about 2.8× (114 vs 315 mm in 72 h); bias correction only reaches 161 mm.</li>
<li>Discharge and soil moisture are <b>proxies</b> (routed runoff index and antecedent-rain index), because GloFAS, ERA5-Land and SMAP need accounts not available here.</li>
<li>+6 h and +12 h are extrapolations (no radar labels at those leads). Probabilities are per 1 km cell, not depth or damage.</li></ul></section>
</main><div id="tip"></div>
<script>
const P={pdata},O={odata},G={geom},M={meta},A={area},I={issues},L={leads},EB={ev};
const W=520,H=431,x0=76.315,x1=76.425,y0=9.415,y1=9.505,k=Math.cos(9.46*Math.PI/180);
const sx=v=>(v-x0)/(x1-x0)*W, sy=v=>H-(v-y0)/(y1-y0)*H*(1);
const B=[0,.05,.1,.2,.3,.5,.7,.9,1.0001],C=["#f4f8fd","#cce3fd","#9dc8f7","#6aabf1","#338ced","#2370cd","#1757ac","#0e3d7e"];
const col=p=>{{for(let i=B.length-2;i>=0;i--) if(p>=B[i]) return C[i]; return C[0]}};
const pts=r=>r.map(q=>sx(q[0])+","+sy(q[1])).join(" ");
const tip=document.getElementById("tip");
function hover(el,txt){{el.onmousemove=e=>{{tip.style.display="block";tip.style.left=e.clientX+12+"px";tip.style.top=e.clientY+12+"px";tip.textContent=txt}};el.onmouseleave=()=>tip.style.display="none"}}
function base(svg,img){{svg.innerHTML="";const ns="http://www.w3.org/2000/svg";
 if(img&&document.getElementById("ext").checked){{const im=document.createElementNS(ns,"image");im.setAttribute("href","data:image/png;base64,{extent_png}");
 im.setAttribute("x",sx(EB.west));im.setAttribute("y",sy(EB.north));im.setAttribute("width",sx(EB.east)-sx(EB.west));im.setAttribute("height",sy(EB.south)-sy(EB.north));im.setAttribute("preserveAspectRatio","none");svg.appendChild(im)}}
 const a=document.createElementNS(ns,"polygon");a.setAttribute("points",pts(A));a.setAttribute("fill","none");a.setAttribute("stroke","#191919");svg.appendChild(a);return ns}}
function drawP(){{const key=document.getElementById("iss").value+"|"+document.getElementById("lead").value,svg=document.getElementById("psvg"),ns=base(svg,false),d=P[key],m=M[key];
 for(const c in G){{const p=d[c],g=document.createElementNS(ns,"polygon");g.setAttribute("points",pts(G[c]));g.setAttribute("fill",col(p));g.setAttribute("stroke",p>={cut}?"#191919":"#fff");g.setAttribute("stroke-width",p>={cut}?2:1);hover(g,"cell "+c+": p = "+p.toFixed(3));svg.appendChild(g)}}
 document.getElementById("pm").innerHTML="<b>Issue</b> "+key.split("|")[0]+" ("+m.issue_ist+") · <b>Lead</b> +"+key.split("|")[1]+" h · <b>Valid</b> "+m.valid+" ("+m.valid_ist+")<br>Expected share "+(m.share*100).toFixed(1)+"% · latest radar used "+m.prior+" · observed at valid: "+(typeof m.obs==="string"?m.obs:(m.obs*100).toFixed(1)+"%");}}
function drawO(){{const t=document.getElementById("obs").value,svg=document.getElementById("osvg"),ns=base(svg,true),d=O[t];let n=0;
 for(const c in G){{const e=d[c],g=document.createElementNS(ns,"polygon");n+=e;g.setAttribute("points",pts(G[c]));g.setAttribute("fill",e?"#e8590c":"none");g.setAttribute("fill-opacity",e?0.2:0);g.setAttribute("stroke",e?"#7a2e05":"#bbb");g.setAttribute("stroke-width",e?2.5:0.6);hover(g,"cell "+c+": "+(e?"observed event":"no event"));svg.appendChild(g)}}
 document.getElementById("om").innerHTML="<b>Observation time</b> "+t+" (Sentinel-1 pass) · "+n+" of 80 cells in anomalous inundation. No issue/valid time: this is an observation, not a forecast.";}}
const si=document.getElementById("iss"),sl=document.getElementById("lead"),so=document.getElementById("obs");
I.forEach(v=>si.add(new Option(v,v)));L.forEach(v=>sl.add(new Option("+"+v+" h",v)));Object.keys(O).sort().forEach(v=>so.add(new Option(v,v)));
si.value="{hi_issue}";sl.value="{hi_lead}";
if(location.hash.length>1){{const h=decodeURIComponent(location.hash.slice(1)).split("|");if(I.includes(h[0]))si.value=h[0];if(h[1]&&L.includes(+h[1]))sl.value=h[1]}}
function syncObs(){{const m=M[si.value+"|"+sl.value],v=Object.keys(O).filter(t=>Math.abs(new Date(t)-new Date(m.valid))<3*3600e3);if(v.length) so.value=v[0];else so.value=Object.keys(O).sort().filter(t=>new Date(t)<=new Date(m.valid)).pop()||so.options[0].value}}
si.onchange=sl.onchange=()=>{{syncObs();drawP();drawO()}};so.onchange=drawO;document.getElementById("ext").onchange=drawO;syncObs();drawP();drawO();
</script></body></html>"""
