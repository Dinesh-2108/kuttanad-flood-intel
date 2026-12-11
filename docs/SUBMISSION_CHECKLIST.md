# Phase 4 submission checklist

| Phase 4 requirement | Evidence | Status |
|---|---|---|
| Detection and prediction in one demonstrable workflow | `run_demo.py` (CLI, 6 stages), `demo.ipynb` (executed), `outputs/dashboard.html` (offline UI) | Done |
| Show the study area | Stage 1, `outputs/figures/01_study_area.png`, dashboard section 1 | Done |
| Show the input data | `outputs/figures/02_inputs_timeline.png`, dashboard section 2, REPORT §1–3, `docs/DATA_ACCESS.md` | Done |
| Show the execution steps | Stage output and `outputs/run_log.txt`, dashboard section 3, notebook cells | Done |
| Show detection and prediction outputs | `detection/results/*.tif`, figures 03–05, `outputs/*.geojson`, dashboard sections 4–7 | Done |
| Issue time and valid time for each prediction | `outputs/predictions_window.csv`, `predicted_cells.geojson`, `layer_catalogue.csv`, map titles, dashboard explorer and table; enforced by `--stage check` | Done |
| Observed and predicted layers kept apart | `layer_type` field everywhere; orange vs blue; observed layers carry `observation_utc` only; enforced by `--stage check` | Done |
| Final report | `REPORT.md` (Phases 1–4, limitations); phase packages in `phase1/`, `detection/`, `prediction/` | Done |
| Code repository | Git-ready folder with an initial commit (`.gitignore`, `.gitattributes`, pinned requirements) | Ready; **not yet pushed to a hosted repository** |
| Demo video | `docs/DEMO_VIDEO_SCRIPT.md` (script and storyboard), `docs/screenshots/`, `outputs/figures/` | **To be recorded by the team** |
| Setup instructions, dependencies, configuration examples | `README.md`, `requirements*.txt`, `requirements-lock.txt`, `config/demo.toml`, `config/quick.toml` | Done |
| Instructions for obtaining the open datasets | `docs/DATA_ACCESS.md` | Done |
| Supporting result files | `outputs/`, `detection/results/`, `prediction/results/` | Done |

## Tests run for this package (Python 3.13.18, Linux)

- `python run_demo.py`: all six stages pass. `detection/verify.py` PASS, `prediction/verify.py` passed (125 radar dates, 6,000 held-out and 1,600 case cell forecasts, time controls, rolling-origin cut-offs), integrated check passed (29 observed layers, 20 predicted layers, 1,600 + 2,000 cell rows).
- `phase1/verify.mjs` (Node 22) PASS: grids, rainfall, scene records, drainage groups, catalogue dates, forecast selections and snapshot hashes.
- `verify.py --snapshot` passes in `detection/` and `prediction/` on the shipped files.
- Re-running produces CSV and JSON results identical to the Phase 2 and Phase 3 deliveries.
- `demo.ipynb` executes headless with no errors.
