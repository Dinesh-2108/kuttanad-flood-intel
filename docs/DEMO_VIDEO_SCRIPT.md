# Demo video: script and storyboard

**This video has not been recorded yet.** This file is a ready-to-record plan. A team member records the screen while following it. Every still it needs is already in `docs/screenshots/` and `outputs/figures/`.

- Target length: **4 to 5 minutes**. Format: 1920×1080 screen recording with voice-over.
- Tools: OBS Studio (free) or the built-in recorder (Windows: Win+Alt+R, macOS: Cmd+Shift+5).
- Before recording: extract the repo, create the venv and install `requirements.txt`, so the live run in scene 3 doesn't wait on downloads. Use a terminal font of at least 16 pt, and set the browser zoom to 110%.
- Keep the red **EXPERIMENTAL – not an official flood warning** line visible whenever forecasts are on screen.

## Storyboard

| # | Time | On screen | Asset or action | Voice-over (read as written) |
|---|---|---|---|---|
| 1 | 0:00–0:20 | Title card, then the dashboard header with the red warning bar | `docs/screenshots/01_dashboard_study_area.png` (top) | "This is an open-data flood intelligence prototype for Kuttanad in Kerala, tested on the August 2018 floods. It detects flooding from satellite radar and gives an experimental flood likelihood up to 72 hours ahead. These are research outputs, not official warnings." |
| 2 | 0:20–0:45 | Study area figure | `outputs/figures/01_study_area.png` | "The study window covers 97 square kilometres of paddy polders at the edge of Vembanad lake. Much of it lies below sea level. Forecasts are made for 80 one-kilometre cells, outlined in blue." |
| 3 | 0:45–1:40 | Terminal: run `python run_demo.py` live; let stages 1–6 scroll | live; fallback still: `docs/screenshots/03_dashboard_execution_steps.png` | "One command runs everything. First it checks the Phase 1 study-area and data-readiness files, and the delivered data against their hashes. Stage three runs flood detection on Sentinel-1 and verifies it. Stage four runs the 72-hour likelihood model and re-checks every time rule. Stage five builds the integrated products, and stage six checks that every forecast has a consistent issue time, valid time and lead, and that observed layers carry no forecast times. The run takes about half a minute on a laptop." |
| 4 | 1:40–2:10 | Inputs timeline | `outputs/figures/02_inputs_timeline.png` or `docs/screenshots/02_dashboard_inputs_timeline.png` | "These are the inputs. Grey bars are observed IMD basin rain, with the extreme on 14 to 17 August. Orange marks are radar passes and the observed share of flooded cells. The dotted red pass on 16 July failed our quality check and is not used. Blue lines are forecasts, each starting at its issue time, marked by a triangle." |
| 5 | 2:10–2:40 | Observed layers | `outputs/figures/03_observed_layers.png` | "Everything in orange is observed. On the 21 August radar pass, 20.7 square kilometres show new water compared with the dry season. Permanent water, shown in grey, is kept separate. Sentinel-2 agrees with the radar at an F1 of 0.69." |
| 6 | 2:40–3:25 | Dashboard explorer: start at 24 Aug +72 h, then switch to 18 Aug +72 h, then 13 Aug +6 h | open `outputs/dashboard.html` live; stills: `04_dashboard_explorer.png`, `04b_dashboard_explorer_issue18aug_72h.png`, `04b_dashboard_explorer_issue13aug_6h.png` | "In the explorer, the blue panel is the prediction. Above the map it shows the issue time, the lead and the valid time, in UTC and India time, plus the latest radar the forecast was allowed to use. The orange panel is the observation from the nearest radar pass. It shows only an observation time, because it is not a forecast. Here is the 18 August forecast, valid 21 August. It placed the flood well but under-predicted how far it spread." |
| 7 | 3:25–3:50 | Predicted vs observed figure | `outputs/figures/05_observed_vs_predicted.png` | "On the two cycles that end at a radar pass, the model beat persistence: Brier 0.23 against 0.33, and 0.15 against 0.26, with no false alarms above fifty percent." |
| 8 | 3:50–4:30 | Skill chart, then the limitations list | `outputs/figures/06_skill_summary.png`, `docs/screenshots/08_dashboard_skill_limits.png` | "Across the held-out 2018 and 2019 seasons, the model clearly beats climatology but only ties persistence, the last radar image. The confidence interval spans zero. Forecast rain adds almost nothing, because the forecast rain for the 13 August run was about 2.8 times too low. Discharge and soil moisture are represented by rainfall-based proxies, because GloFAS and ERA5-Land need accounts we did not have." |
| 9 | 4:30–4:50 | Repo in a file browser or on GitHub: README, REPORT, docs/DATA_ACCESS.md | — | "The repository has setup steps, pinned dependencies, example configurations, instructions for getting every open dataset, the final report and all result files. Thank you." |

## Shot checklist

- [ ] Scene 3 shows the full command, and the final line `DONE · EXPERIMENTAL ...`.
- [ ] Scene 6 shows the issue and valid time text box legibly (zoom in during editing if needed).
- [ ] The observed (orange) and predicted (blue) labels are visible in scenes 5–7.
- [ ] No personal folders, browser tabs or notifications are visible.
- [ ] Export as MP4 (H.264), under 200 MB, and name it `kuttanad-phase4-demo.mp4`.
