"""Phase 3 revision: likelihood maps, charts, forecast GeoJSON, case verification and index.html."""
from pathlib import Path
import base64, csv, json, io
from html import escape
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.collections import PatchCollection
from scipy.stats import rankdata

R = Path("results")
def rows(name):
    with open(R / name, newline="") as f: return list(csv.DictReader(f))
BLUE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
cmap = LinearSegmentedColormap.from_list("seq", ["#f4f8fd"] + BLUE)
BOUNDS = [0, .05, .1, .2, .3, .5, .7, .9, 1.0001]
norm = BoundaryNorm(BOUNDS, cmap.N)
INK, INK2, GRID = "#191919", "#666666", "#dddddd"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})

cells = {f["properties"]["cell"]: f for f in json.loads(Path("data/cells.geojson").read_text())["features"]}
cf = rows("cell-forecasts.csv"); wf = rows("forecasts.csv")
issues = sorted({r["issue_utc"] for r in cf}); leads = sorted({int(r["lead_h"]) for r in cf})
area = json.loads(Path("data/study-area.geojson").read_text())["geometry"]["coordinates"][0]

def draw(ax, values, title, outline_events=None):
    patches, vals = [], []
    for c, f in cells.items():
        poly = f["geometry"]["coordinates"][0]
        patches.append(MplPolygon(poly, closed=True))
        vals.append(values.get(c, np.nan))
    vals = np.array(vals, float)
    pc = PatchCollection(patches, cmap=cmap, norm=norm, edgecolor="white", linewidth=0.6)
    pc.set_array(np.ma.masked_invalid(vals)); ax.add_collection(pc)
    na = [p for p, v in zip(patches, vals) if np.isnan(v)]
    ax.add_collection(PatchCollection(na, facecolor="#eeeeee", edgecolor="white", linewidth=0.6, hatch="////"))
    if outline_events:
        ev = [MplPolygon(cells[c]["geometry"]["coordinates"][0], closed=True) for c, e in outline_events.items() if e]
        ax.add_collection(PatchCollection(ev, facecolor="none", edgecolor="#ec4647", linewidth=1.3))
    xs, ys = zip(*area); ax.plot(xs, ys, color=INK2, lw=0.8)
    ax.set_xlim(76.315, 76.425); ax.set_ylim(9.415, 9.505); ax.set_aspect(1 / np.cos(np.radians(9.46)))
    ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=8.5, color=INK, pad=3)
    for s in ax.spines.values(): s.set_visible(False)
    return pc

def legend(fig, pc, y=0.045):
    cax = fig.add_axes([0.25, y, 0.5, 0.018])
    cb = fig.colorbar(pc, cax=cax, orientation="horizontal", ticks=BOUNDS[:-1] + [1])
    cb.ax.set_xticklabels([f"{b:.0%}" for b in BOUNDS[:-1]] + ["100%"]); cb.outline.set_visible(False)
    cb.set_label("Probability of anomalous inundation in the 1 km cell", color=INK2)

def save(fig, name):
    fig.savefig(R / name, dpi=160, facecolor="white"); plt.close(fig)

# 1) Small multiples: 4 cycles x 5 horizons.
fig, axes = plt.subplots(len(issues), len(leads), figsize=(11, 9.6))
fig.subplots_adjust(left=0.11, right=0.99, top=0.9, bottom=0.1, wspace=0.04, hspace=0.18)
for i, iss in enumerate(issues):
    for j, ld in enumerate(leads):
        sub = [r for r in cf if r["issue_utc"] == iss and int(r["lead_h"]) == ld]
        pc = draw(axes[i, j], {int(r["cell"]): float(r["p_mean"]) for r in sub}, f"+{ld} h · valid {sub[0]['valid_utc'][5:16].replace('T', ' ')} UTC")
    axes[i, 0].text(-0.08, 0.5, f"Issued\n{iss[8:10]} Aug 00 UTC", transform=axes[i, 0].transAxes, ha="right", va="center", fontsize=9, color=INK)
fig.suptitle("Kuttanad · Likelihood of anomalous flood-season inundation by 1 km cell (5-member GEFS mean)", fontsize=12, x=0.08, ha="left", y=0.975)
fig.text(0.08, 0.935, "Retrospective reforecast. Hatched cells are mostly permanent water or outside the window and are not assessed.", fontsize=8.5, color=INK2)
legend(fig, pc); save(fig, "likelihood-maps.png")

# 2) Verification maps for the two cycles that end at a radar pass.
ver = []
fig, axes = plt.subplots(2, 3, figsize=(9.6, 6.6))
fig.subplots_adjust(left=0.02, right=0.99, top=0.86, bottom=0.16, wspace=0.05, hspace=0.25)
for i, (iss, ld) in enumerate([(issues[2], 72), (issues[3], 72)]):
    sub = [r for r in cf if r["issue_utc"] == iss and int(r["lead_h"]) == ld]
    obs = {int(r["cell"]): int(r["observed_event"]) for r in sub}
    pm = {int(r["cell"]): float(r["p_mean"]) for r in sub}; pp = {int(r["cell"]): float(r["continuous_persistence_p"]) for r in sub}
    draw(axes[i, 0], pm, f"Model, issued {iss[8:10]} Aug, +72 h", obs)
    draw(axes[i, 1], pp, "Continuous persistence (last radar only)", obs)
    pc = draw(axes[i, 2], {c: float(v) for c, v in obs.items()}, f"Observed {sub[0]['matched_radar_utc'][8:16].replace('T', ' ')} UTC radar (1 = event)")
    y = np.array(list(obs.values())); 
    for name, d in (("model", pm), ("continuous_persistence", pp)):
        p = np.array([d[c] for c in obs]); pos = y.sum(); neg = len(y) - pos
        a = (rankdata(p)[y == 1].sum() - pos * (pos + 1) / 2) / (pos * neg)
        ver.append(dict(issue_utc=iss, lead_h=ld, valid_utc=sub[0]["valid_utc"], matched_radar_utc=sub[0]["matched_radar_utc"],
                        offset_minutes=sub[0]["offset_minutes"], predictor=name, cells=len(y), observed_event_cells=int(pos),
                        brier=float(np.mean((p - y) ** 2)), auc=float(a), expected_event_cells=float(p.sum()),
                        hits_at_0_5=int(((p >= .5) & (y == 1)).sum()), false_alarms_at_0_5=int(((p >= .5) & (y == 0)).sum())))
fig.suptitle("Spatial check against the next radar pass (red outline = cell observed in anomalous inundation)", fontsize=11, x=0.02, ha="left")
legend(fig, pc, 0.075); save(fig, "verification-maps.png")
with open(R / "case-verification.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(ver[0])); w.writeheader(); w.writerows(ver)

# 3) Window summary chart: expected share of cells by horizon, with persistence.
fig, axes = plt.subplots(1, 4, figsize=(11, 3.4), sharey=True)
fig.subplots_adjust(left=0.07, right=0.99, top=0.78, bottom=0.2, wspace=0.08)
for ax, iss in zip(axes, issues):
    g = [r for r in wf if r["issue_utc"] == iss]; x = [int(r["lead_h"]) for r in g]
    ax.fill_between(x, [float(r["refit_share_p10"]) for r in g], [float(r["refit_share_p90"]) for r in g], color="#cce3fd", lw=0, label="Training-refit 10–90%")
    ax.plot(x, [float(r["expected_share"]) for r in g], color=S1, lw=2, marker="o", ms=4, label="Model (member mean)")
    ax.plot(x, [float(r["continuous_persistence_share"]) for r in g], color=S2, lw=2, ls="--", label="Continuous persistence")
    for r in g:
        if r["observed_share"]:
            ax.plot(int(r["lead_h"]), float(r["observed_share"]), marker="D", ms=8, color=INK, mec="white", mew=1.5, ls="none", label="Observed (radar)")
    ax.set_title(f"Issued {iss[8:10]} Aug 00 UTC", fontsize=9.5); ax.set_xticks(leads); ax.set_xlabel("Horizon (h)")
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_ylim(0, 0.8)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
axes[0].set_ylabel("Share of assessed land cells")
h, l = axes[3].get_legend_handles_labels(); hh = dict(zip(l, h))
fig.legend(hh.values(), hh.keys(), loc="upper left", ncol=4, frameon=False, bbox_to_anchor=(0.07, 0.95), fontsize=8.5)
fig.suptitle("Expected share of the window in anomalous inundation", x=0.07, ha="left", fontsize=11, y=0.99)
save(fig, "forecast-chart.png")

# 4) GEFS vs IMD for the event.
ev = json.loads((R / "gefs-bias.json").read_text())["event_13aug2018"]
fig, ax = plt.subplots(figsize=(7.2, 3.0)); fig.subplots_adjust(left=0.36, right=0.97, top=0.82, bottom=0.18)
labs = ["IMD observed, point 9.5N 76.75E", "GEFS control, point", "IMD observed, basin mean", "GEFS control, basin, bias-corrected", "GEFS control, basin mean"]
vals = [ev["imd_point_14_16_aug_mm"], ev["gefs_c00_point_72h_mm"], ev["imd_basin_14_16_aug_mm"], ev["gefs_c00_basin_72h_bias_corrected_mm"], ev["gefs_c00_basin_72h_mm"]]
cols = [INK2, S1, INK2, S3, S1]
ax.barh(range(5), vals, color=cols, height=0.6)
for i, v in enumerate(vals): ax.text(v + 6, i, f"{v:.0f} mm", va="center", fontsize=8.5)
ax.set_yticks(range(5)); ax.set_yticklabels(labs); ax.invert_yaxis(); ax.set_xlim(0, 700)
ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.set_xlabel("Rain, 13 Aug 00 UTC to 16 Aug ~03 UTC (mm)")
fig.suptitle("GEFS 13 Aug 2018 run vs IMD observed, same 72 h window", x=0.02, ha="left", fontsize=11)
save(fig, "gefs-vs-imd.png")

# 5) GeoJSON: one feature per cell per forecast.
feats = []
for r in cf:
    c = int(r["cell"]); props = {k: (float(v) if k not in ("issue_utc", "valid_utc", "prior_radar_utc", "matched_radar_utc") and v not in ("",) and k != "cell" and k != "lead_h" else v) for k, v in r.items()}
    props["cell"] = c; props["lead_h"] = int(r["lead_h"])
    feats.append({"type": "Feature", "geometry": cells[c]["geometry"], "properties": props})
(R / "forecast-cells.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}))

# 6) index.html (self-contained).
def img(name): return "data:image/png;base64," + base64.b64encode((R / name).read_bytes()).decode()
ev_json = json.loads((R / "evaluation.json").read_text()); m = ev_json["metrics"]
NAMES = {"model": "Multivariate model (rolling origin)", "no_forecast_rain": "Same model without forecast rain",
         "state_and_terrain": "Radar state + terrain only", "continuous_persistence": "Continuous persistence (last radar)",
         "frozen_reference_model": "Multivariate model, 2015–17 fit only", "binary_persistence": "Binary persistence",
         "climatology": "Climatology (cell event rate)"}
def mtable(key):
    s = m[key]; out = [f"<tr><th>Predictor</th><th>Brier</th><th>AUC</th><th>Skill vs climatology</th><th>Model minus this (95% CI)</th></tr>"]
    for k, n in NAMES.items():
        d = s["model_minus"].get(k)
        ci = "" if d is None else f"{d['difference']:+.4f} ({d['ci95'][0]:+.4f} to {d['ci95'][1]:+.4f})"
        out.append(f"<tr><td>{n}</td><td>{s[k]['brier']:.4f}</td><td>{s[k]['auc']:.3f}</td><td>{s[k]['brier_skill_vs_climatology']:+.2f}</td><td>{ci}</td></tr>")
    return "<table>" + "".join(out) + "</table>"
ft = ["<tr><th>Issued (UTC)</th><th>Horizon</th><th>Valid (UTC)</th><th>Expected share</th><th>Member range</th><th>Refit 10–90%</th><th>Cells ≥50%</th><th>Persistence share</th><th>GEFS basin rain raw / corrected (mm)</th><th>Observed share</th></tr>"]
for r in wf:
    ft.append(f"<tr><td>{r['issue_utc']}</td><td>+{r['lead_h']} h</td><td>{r['valid_utc']}</td><td>{float(r['expected_share']):.1%}</td>"
              f"<td>{float(r['expected_share_member_min']):.1%}–{float(r['expected_share_member_max']):.1%}</td>"
              f"<td>{float(r['refit_share_p10']):.1%}–{float(r['refit_share_p90']):.1%}</td><td>{r['cells_p_ge_50']}</td>"
              f"<td>{float(r['continuous_persistence_share']):.1%}</td><td>{float(r['forecast_rain_raw_mm_mean']):.0f} / {float(r['forecast_rain_bc_mm_mean']):.0f}</td>"
              f"<td>{'' if not r['observed_share'] else format(float(r['observed_share']), '.1%')}</td></tr>")
html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Kuttanad Phase 3 (revised) · location-based flood likelihood</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
body{{font-family:system-ui,-apple-system,Segoe UI,sans-serif;color:#191919;max-width:1180px;margin:2rem auto;padding:0 1rem;line-height:1.5}}
h1{{font-size:1.6rem;margin-bottom:.2rem}} h2{{font-size:1.15rem;margin-top:2rem}} .note{{color:#666}}
table{{border-collapse:collapse;font-size:.85rem;margin:.6rem 0;width:100%}} th,td{{border-bottom:1px solid #e3e3e3;padding:.3rem .45rem;text-align:left}}
th{{background:#f6f7f8}} img{{max-width:100%;border:1px solid #eee}}
</style></head><body>
<h1>Kuttanad · location-based likelihood of anomalous flood-season inundation, 6–72 h</h1>
<p class="note">Phase 3 revised submission · Kerala, August 2018 · retrospective GEFSv12 reforecast · experimental, not a warning product. See REPORT.md and CHANGELOG.md.</p>
<h2>Likelihood maps, four cycles × five horizons</h2><img src="{img('likelihood-maps.png')}" alt="Grid of 20 maps of 1 km cell probabilities">
<h2>Window summary</h2><img src="{img('forecast-chart.png')}" alt="Expected share of cells by horizon">
<table>{''.join(ft)}</table>
<h2>Spatial check against later radar</h2><img src="{img('verification-maps.png')}" alt="Model, persistence and observed maps for 21 and 27 August">
<h2>Held-out evaluation, cell level (2018 and 2019 flood seasons, leads 24/48/72 h)</h2>
<p>{m['all_test']['n_label_dates']} radar dates × 3 leads × {ev_json['target']['assessed_cells']} cells. Differences are model Brier minus the named predictor (negative = model better); 95% intervals from a paired moving-block bootstrap over dates.</p>
{mtable('all_test')}<h3>2018 only</h3>{mtable('test_2018')}<h3>2019 only (independent year)</h3>{mtable('test_2019')}
<h2>Forecast rain bias</h2><img src="{img('gefs-vs-imd.png')}" alt="GEFS versus IMD rainfall bars">
</body></html>"""
Path("index.html").write_text(html)
print("wrote maps, charts, geojson, case-verification, index.html")
for v in ver: print(v)
