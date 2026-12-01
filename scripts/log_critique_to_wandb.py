"""Log the stage-2 critique results to W&B in offline mode.

The per-configuration JSON files under ``results/critique`` are the primary
record.  This script opens one offline W&B run per experiment family, logs a
run-level table plus the headline scalars, and writes the local run ids to
``reports/critique/wandb_runs.json``.  Nothing is uploaded.

Usage:
    python scripts/log_critique_to_wandb.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402
import wandb  # noqa: E402

from aklo.tracking import WandbLogger  # noqa: E402

for _stream in (sys.stdout, sys.stderr):
    _reconfigure = getattr(_stream, "reconfigure", None)
    if _reconfigure is not None:
        try:
            _reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass

RESULTS = ROOT / "results" / "critique"
OUTPUT = ROOT / "reports" / "critique"

METRICS = [
    "ace_mean",
    "deployed_loss_mean",
    "component_loss_mean",
    "surrogate_mean",
    "bound_per_sample",
    "bound_over_ace",
    "bound_over_trivial",
    "surrogate_auc",
    "meta_loss_fraction_above_one",
    "beta_e2_over_e_mean",
    "meta_regret_over_bound",
    "cover_ratio_mean",
    "restarts_mean",
    "seconds_per_task",
]


def _load(experiment: str) -> list[dict[str, Any]]:
    """Load all JSON payloads of one experiment family."""
    payloads = []
    for path in sorted((RESULTS / experiment).glob("*.json")):
        with open(path, encoding="utf-8") as handle:
            payloads.append(json.load(handle))
    return payloads


def _rows(payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flatten payloads into the columns of the W&B table."""
    rows = []
    for payload in payloads:
        summary = payload.get("summary", {})
        extra = payload.get("extra", {})
        row = {
            "run": path_name(payload),
            "dataset": payload.get("dataset"),
            "method": payload.get("method"),
            "seed": payload.get("seed"),
            "meta_loss": payload.get("meta_loss"),
            "n_tasks": payload.get("n_tasks"),
            "tau": extra.get("tau"),
            "R": extra.get("R"),
            "restart": extra.get("restart"),
            "horizon_scale": extra.get("horizon_scale"),
            "ablation": extra.get("ablation"),
        }
        for metric in METRICS:
            row[metric] = summary.get(metric)
        rows.append(row)
    return rows


def path_name(payload: dict[str, Any]) -> str:
    """Return a stable display name for one run."""
    parts = [
        str(payload.get("experiment")),
        str(payload.get("dataset")),
        str(payload.get("method")),
        f"seed{payload.get('seed')}",
    ]
    extra = payload.get("extra", {})
    for key in ("tau", "R", "restart", "horizon_scale", "ablation"):
        if key in extra:
            parts.append(f"{key}={extra[key]}")
    return "-".join(parts)


def main() -> int:
    """Log every experiment family and write the local run manifest."""
    if "WANDB_MODE" not in os.environ:
        os.environ["WANDB_MODE"] = "offline"
    OUTPUT.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {}
    for experiment in (
        "e9_surrogate",
        "e10_horizon",
        "e10_theorem",
        "e10_ablation",
        "e11_cover",
        "e11_timing",
    ):
        payloads = _load(experiment)
        if not payloads:
            print(f"[skip] {experiment}: no JSON records")
            continue
        rows = _rows(payloads)
        frame = pd.DataFrame(rows)
        logger = WandbLogger(
            config={
                "experiment": experiment,
                "stage": "critique",
                "n_runs": len(rows),
                "datasets": sorted(frame["dataset"].dropna().unique().tolist()),
            },
            run_name=f"stage2-{experiment}-summary",
            group="stage2-critique",
            tags=["stage2", experiment, "summary"],
            enabled=True,
        )
        logger.init()
        if logger.run is None:
            print(f"[skip] {experiment}: W&B could not start")
            continue
        table = wandb.Table(dataframe=frame)
        logger.run.log({"runs": table})
        for dataset in sorted(frame["dataset"].dropna().unique()):
            part = frame[frame["dataset"] == dataset]
            for metric in METRICS:
                values = pd.to_numeric(part[metric], errors="coerce").dropna()
                if not values.empty:
                    logger.run.summary[f"{dataset}/{metric}_mean"] = float(values.mean())
        logger.run.summary["n_runs"] = len(rows)
        logger.finish()
        manifest[experiment] = {
            "run_id": logger.run_id,
            "run_dir": logger.run_dir,
            "url": logger.url,
            "n_runs": len(rows),
        }
        print(f"{experiment}: {len(rows)} runs -> {logger.run_id} ({logger.run_dir})")
    path = OUTPUT / "wandb_runs.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=False)
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
