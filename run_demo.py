"""Kuttanad flood intelligence: one command for the whole Phase 4 demonstration.

    python run_demo.py                       # full run with config/demo.toml
    python run_demo.py --config config/quick.toml
    python run_demo.py --stage integrate     # one stage only

Stages: area, snapshot (Phase 1 + byte checks), detect, predict, integrate, check (all = every stage in order).
Each stage prints what it does; the full log goes to outputs/run_log.txt.
"""
from __future__ import annotations
import argparse, json, shutil, subprocess, sys, time, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from workflow import integrate  # noqa: E402

LOG: list[str] = []


def say(msg=""):
    print(msg, flush=True); LOG.append(msg)


def pick(script, lines):
    """Choose the informative lines of each script's output for the console."""
    if script == "forecast.py":   # pooled 2018+2019 held-out block only
        blk = lines[lines.index(next(l for l in lines if l.startswith("all_test"))):]
        blk = blk[:next((i for i, l in enumerate(blk) if l.startswith("test_2018")), len(blk))]
        keys = ("all_test", "model   ", "continuous_persistence", "climatology")
        return [l for l in blk if any(k in l for k in keys)]
    if script == "present.py":
        return [l for l in lines if l.startswith("wrote")]
    if script == "detect.py":
        return []
    return lines[-4:]


def sh(script, cwd, *args, ok_fail=False, exe=None):
    cmd = [exe or sys.executable, script, *args]
    say(f"  $ (cd {cwd.relative_to(ROOT)}) {'node' if exe else 'python'} {' '.join([script, *args])}")
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip().splitlines()
    tail = out[-6:] if p.returncode else pick(script, out)
    for line in tail:
        say("    " + line[:160])
    say(f"    -> exit {p.returncode} in {time.time() - t0:.1f} s")
    if p.returncode and not ok_fail:
        raise SystemExit(f"Stage failed: {script} in {cwd}")
    return p.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config/demo.toml")
    ap.add_argument("--stage", default="all", choices=["all", "area", "snapshot", "detect", "predict", "integrate", "check"])
    a = ap.parse_args()
    cfg = tomllib.loads((ROOT / a.config).read_text())
    det, pred, out = (ROOT / cfg["paths"][k] for k in ("detection", "prediction", "outputs"))
    out.mkdir(parents=True, exist_ok=True)
    want = lambda s: a.stage in ("all", s)
    say("=" * 78)
    say("KUTTANAD FLOOD INTELLIGENCE · Phase 4 integrated workflow")
    say(cfg["demo"]["label"])
    say(f"config: {a.config} · python {sys.version.split()[0]}")
    say("=" * 78)

    if want("area"):
        area = json.loads((pred / "data/study-area.geojson").read_text())["geometry"]["coordinates"][0]
        cells = json.loads((pred / "data/cells.geojson").read_text())["features"]
        lons, lats = zip(*area)
        say("[1] STUDY AREA")
        say(f"    Kuttanad window {min(lons)}-{max(lons)} E, {min(lats)}-{max(lats)} N (~97 km2), event: Kerala floods Aug 2018")
        say(f"    {sum(f['properties']['assessed'] for f in cells)} assessed 1 km forecast cells of {len(cells)}; detection grid 10 m EPSG:32643")
    if want("snapshot") and cfg["run"]["snapshot_check"]:
        say("[2] DATA CHECKS (Phase 1 readiness; delivered bytes vs SHA256SUMS - a mismatch after an earlier run is expected for PNGs)")
        p1 = ROOT / cfg["paths"].get("phase1", "phase1")
        node = shutil.which("node")
        if node and p1.exists():
            sh("verify.mjs", p1, exe=node, ok_fail=True)   # Phase 1 study area, scenes, rain, catchments, hashes
        else:
            say("    Phase 1 check skipped (needs Node.js 22-24 and phase1/)")
        sh("verify.py", det, "--snapshot", ok_fail=True)
        sh("verify.py", pred, "--snapshot", ok_fail=True)
    if want("detect"):
        say("[3] FLOOD DETECTION · OBSERVED (Phase 2: Sentinel-1 change detection, Sentinel-2 cross-check)")
        if cfg["run"]["detect"]:
            sh("detect.py", det); sh("verify.py", det); sh("figures.py", det)
        else:
            say("    skipped by config: using shipped detection/results"); sh("verify.py", det)
    if want("predict"):
        say("[4] FLOOD LIKELIHOOD · PREDICTED (Phase 3: 80 cells x 4 cycles x 5 leads, experimental)")
        if cfg["run"]["predict"]:
            for s in ("prepare_cells.py", "forecast.py", "present.py", "verify.py"):
                sh(s, pred)
        else:
            say("    skipped by config: using shipped prediction/results"); sh("verify.py", pred)
    if want("integrate"):
        say("[5] INTEGRATION (Phase 4: layer catalogue, observed vs predicted figures, dashboard)")
        if a.stage == "all":
            (out / "run_log.txt").write_text("\n".join(LOG))
        s = integrate.run(cfg, ROOT)
        say(f"    {s['observed_layers']} OBSERVED layers, {s['predicted_layers']} PREDICTED layers, {s['predicted_cell_rows']} predicted cell rows")
        say(f"    held-out Brier: model {s['held_out_brier']['model']:.3f}, persistence {s['held_out_brier']['persistence']:.3f}, climatology {s['held_out_brier']['climatology']:.3f}")
        for f in s["figures"]:
            say(f"    figure: {f}")
        say(f"    open: {(out / 'dashboard.html').relative_to(ROOT)}")
    if want("check"):
        say("[6] INTEGRATED CHECKS")
        say("    " + integrate.check(cfg, ROOT))
    say("DONE · " + cfg["demo"]["label"])
    if a.stage == "all":   # keep the full-run log; single stages write their own file
        (out / "run_log.txt").write_text("\n".join(LOG) + "\n")
    else:
        (out / f"run_log_{a.stage}.txt").write_text("\n".join(LOG) + "\n")
    if a.stage == "all":   # refresh the dashboard so it embeds the complete log
        integrate.run(cfg, ROOT)


if __name__ == "__main__":
    main()
