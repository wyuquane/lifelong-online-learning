"""Run the stage-2 critique experiments and track them with W&B (offline).

The stage-2 experiments do not retrain the paper's main matrix.  They
instrument the same learners and streams to measure the gaps that the
theoretical critique names:

* ``e9``: the theorem's surrogate loss versus the deployed ACE;
* ``e9-confidence``: per-sample confidence deciles for the surrogate;
* ``e10-horizon``: the algorithm's dependence on the unknown task length;
* ``e10-theorem``: a theorem-faithful schedule (projection, ``eta_i``,
  bounded meta loss) and the price of the theorem's ``R``;
* ``e10-factorial``: a 4-factor ablation of projection, lambda, eta and meta
  loss;
* ``e10-rsweep``: the theorem-faithful projection-radius sweep;
* ``e11``: the AKLOMS cover size, restarts and cover-check overhead.

Every run saves a JSON record under ``results/critique`` and, unless
``--no-wandb`` is passed, a W&B run in offline mode.  Nothing is uploaded.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
from scipy import sparse  # noqa: E402

from aklo.config import load_yaml  # noqa: E402
from aklo.critique import (  # noqa: E402
    cover_mismatch,
    summarize_decomposition,
)
from aklo.data import load_dataset  # noqa: E402
from aklo.data.stream import prepare_stream  # noqa: E402
from aklo.theory import analyze_trace, trace_stream  # noqa: E402
from aklo.tracking import WandbLogger  # noqa: E402

OUTPUT = ROOT / "results" / "critique"


def _seeds(value: str) -> list[int]:
    """Parse ``0-4`` or ``0,1,2`` into an integer list."""
    if "-" in value and "," not in value:
        start, end = value.split("-", 1)
        return list(range(int(start), int(end) + 1))
    return [int(item) for item in value.split(",") if item.strip()]


def _floats(value: str) -> list[float]:
    """Parse a comma-separated list of floats."""
    return [float(item) for item in value.split(",") if item.strip()]


def _max_row_norm(X: Any) -> float:
    """Return the largest Euclidean row norm of a dense or sparse matrix."""
    if sparse.issparse(X):
        row_norms = np.sqrt(np.asarray(X.multiply(X).sum(axis=1)).ravel())
        return float(np.max(row_norms))
    return float(np.max(np.linalg.norm(np.asarray(X, dtype=np.float64), axis=1)))


def _task_metrics(summary: dict[str, Any]) -> dict[str, Any]:
    """Extract the scalar metrics that are logged to W&B."""
    keys = (
        "ace_mean",
        "deployed_loss_mean",
        "component_loss_mean",
        "surrogate_mean",
        "bound_per_sample",
        "trivial_bound_per_sample",
        "surrogate_over_ace",
        "bound_over_ace",
        "bound_over_trivial",
        "surrogate_auc",
        "component_auc",
        "deployed_auc",
        "meta_loss_max",
        "meta_loss_fraction_above_one",
        "beta_e2_over_e_mean",
        "meta_regret_mean",
        "regret_bound_mean",
        "meta_regret_over_bound",
        "expert_loss_mean",
        "current_oracle_mean",
        "oracle_sum_per_sample",
        "min_oracle_per_sample",
        "mean_alpha",
        "mean_epsilon",
        "max_weight_norm",
        "restarts_mean",
        "cover_ratio_mean",
        "cover_seconds_mean",
        "meta_predict_seconds_mean",
    )
    return {key: summary.get(key) for key in keys}


def _save(
    experiment: str,
    run_name: str,
    payload: dict[str, Any],
) -> Path:
    """Write one result JSON under ``results/critique/<experiment>``."""
    directory = OUTPUT / experiment
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{run_name}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
    return path


def _logger(
    experiment: str,
    run_name: str,
    config: dict[str, Any],
    enabled: bool,
) -> WandbLogger:
    """Create an offline W&B logger for one diagnostic run."""
    logger = WandbLogger(
        config=config,
        run_name=run_name,
        group=f"{experiment}-{config.get('dataset', 'unknown')}",
        tags=[f"stage2-{experiment}", config.get("dataset", "unknown")],
        enabled=enabled,
    )
    logger.init()
    return logger


def _analyze(
    traces: list[Any],
    stream: Any,
    meta_loss: str,
    current_loss: str,
    bounds: bool,
    R: float | None,
    tau: float | None,
    packing_tasks: int = 10,
) -> dict[str, Any]:
    """Build the decomposition summary and optionally the theorem analysis."""
    analysis = None
    if bounds:
        indices = None
        if tau is not None:
            candidates = list(range(1, len(traces)))
            if candidates:
                positions = np.linspace(
                    0, len(candidates) - 1, min(packing_tasks, len(candidates))
                )
                indices = {
                    candidates[int(round(position))] for position in positions
                }
        analysis = analyze_trace(
            traces,
            stream.task_type,
            meta_loss=meta_loss,
            current_loss=current_loss,
            R=R,
            R_multipliers=(),
            tau=tau,
            packing_task_indices=indices,
        )
    summary = summarize_decomposition(
        traces,
        stream.task_type,
        meta_loss=meta_loss,
        current_loss=current_loss,
        analysis=analysis,
    )
    if analysis is not None:
        theory_summary = analysis.get("summary", {})
        summary["theory"] = {
            key: theory_summary.get(key)
            for key in (
                "K",
                "R",
                "R_observed",
                "median_CE",
                "median_bound_proof",
                "median_bound_display",
                "median_ratio_proof",
                "median_ratio_display",
                "fraction_ce_le_bound_proof",
                "fraction_ce_le_bound_display",
                "corollary_1_1_feasible_fraction",
                "corollary_1_2_median_ratio_cover_size",
                "corollary_1_2_median_cover_size",
                "corollary_1_2_median_knowledge_size",
            )
        }
    if tau is not None and traces:
        candidates = [
            index
            for index, trace in enumerate(traces)
            if trace.member_loss.size and trace.member_pred.shape[1] >= 2
        ]
        if candidates:
            positions = np.linspace(
                0, len(candidates) - 1, min(10, len(candidates))
            )
            selected = [candidates[int(round(position))] for position in positions]
            mismatches = [cover_mismatch(traces[index], tau) for index in selected]
            summary["cover_mismatch"] = {
                "tau": float(tau),
                "prediction_cover_mean": float(
                    np.mean([item["prediction_cover"] for item in mismatches])
                ),
                "prediction_packing_2tau_mean": float(
                    np.mean(
                        [
                            item.get("prediction_packing_2tau", float("nan"))
                            for item in mismatches
                        ]
                    )
                ),
                "loss_packing_tau_mean": float(
                    np.mean([item["loss_packing_tau"] for item in mismatches])
                ),
                "loss_packing_2tau_mean": float(
                    np.mean([item["loss_packing_2tau"] for item in mismatches])
                ),
                "prediction_close_loss_far_fraction_mean": float(
                    np.mean(
                        [
                            item["prediction_close_loss_far_fraction"]
                            for item in mismatches
                        ]
                    )
                ),
            }
    return summary


def run_one(
    experiment: str,
    dataset: str,
    method: str,
    seed: int,
    tasks: int | None,
    overrides: dict[str, Any],
    meta_loss: str,
    current_loss: str,
    bounds: bool,
    R: float | None,
    tau: float | None,
    wandb_enabled: bool,
    extra: dict[str, Any] | None = None,
    run_suffix: str = "",
    trace_members: bool = True,
) -> dict[str, Any]:
    """Trace one learner, summarize it, and save the result."""
    data_config = load_yaml(ROOT / "configs" / "data" / f"{dataset}.yaml")
    model_config = load_yaml(ROOT / "configs" / "models" / f"{method}.yaml")
    data_seed = 0
    stream = load_dataset(dataset, data_config, data_seed, root=ROOT)
    stream = prepare_stream(stream, seed)
    if tasks is not None:
        stream.tasks = stream.tasks[:tasks]

    config = dict(model_config)
    config.update(overrides)
    run_name = f"{experiment}-{dataset}-{method}-s{seed}-" + "-".join(
        f"{key}{value:g}" if isinstance(value, float) else f"{key}{value}"
        for key, value in sorted(overrides.items())
        if key
        in {
            "epsilon_horizon_scale",
            "tau",
            "R",
            "restart",
            "meta_loss",
            "theorem_schedule",
        }
    )
    if run_suffix:
        run_name += f"-{run_suffix}"
    run_name = run_name.rstrip("-")

    logger = _logger(
        experiment,
        run_name,
        {
            "experiment": experiment,
            "dataset": dataset,
            "method": method,
            "seed": seed,
            "n_tasks": len(stream.tasks),
            "meta_loss": meta_loss,
            "current_loss": current_loss,
            "overrides": overrides,
            "extra": extra or {},
        },
        wandb_enabled,
    )
    start = time.perf_counter()
    traces = trace_stream(
        stream,
        method,
        config,
        seed=seed,
        model_overrides=overrides,
        max_tasks=tasks,
        trace_members=trace_members,
    )
    elapsed = time.perf_counter() - start
    summary = _analyze(
        traces,
        stream,
        meta_loss=meta_loss,
        current_loss=current_loss,
        bounds=bounds,
        R=R,
        tau=tau,
    )
    summary["train_seconds"] = float(elapsed)
    summary["seconds_per_task"] = float(elapsed / max(1, len(traces)))
    summary["wandb_mode"] = getattr(logger, "mode", None)
    summary["wandb_run_id"] = logger.run_id
    summary["wandb_run_dir"] = logger.run_dir
    if extra:
        summary["extra"] = extra

    for task in summary["tasks"]:
        logger.log(
            {
                "task": task["t"],
                "task/ace": task["ace"],
                "task/deployed": task["deployed_loss"],
                "task/committee": task["component_loss"],
                "task/surrogate": task["surrogate"],
                "task/meta_loss": task["meta_loss_mean"],
                "task/cover": task["cover_size_final"],
                "task/restarts": task["restarts_final"],
            }
        )
    logger.log_summary(_task_metrics(summary))
    logger.finish()

    payload = {
        "experiment": experiment,
        "family": experiment,
        "dataset": dataset,
        "method": method,
        "seed": seed,
        "n_tasks": len(stream.tasks),
        "task_type": stream.task_type,
        "meta_loss": meta_loss,
        "current_loss": current_loss,
        "overrides": overrides,
        "extra": extra or {},
        "summary": summary,
    }
    path = _save(experiment, run_name, payload)
    print(
        f"  {run_name}: ACE={summary['ace_mean']:.4f} "
        f"surrogate={summary['surrogate_mean']:.3f} "
        f"bound/m={summary.get('bound_per_sample', float('nan')):.3f} "
        f"{elapsed:.2f}s -> {path.relative_to(ROOT)}"
    )
    return payload


def _e9(args: argparse.Namespace) -> int:
    """Run the surrogate-versus-deployed comparison."""
    datasets = args.datasets.split(",")
    seeds = _seeds(args.seeds)
    for dataset in datasets:
        task_type = load_yaml(ROOT / "configs" / "data" / f"{dataset}.yaml")[
            "task_type"
        ]
        losses = ["squared", "hinge"] if task_type == "classification" else ["squared"]
        if args.meta_losses:
            losses = args.meta_losses.split(",")
        if task_type != "classification":
            losses = [loss for loss in losses if loss in {"squared", "clipped_squared", "absolute"}]
        for meta_loss in losses:
            for method in ["aklo", "itol"]:
                for seed in seeds:
                    overrides: dict[str, Any] = {"meta_loss": meta_loss}
                    if method == "itol":
                        overrides = {}
                    run_one(
                        "e9_surrogate",
                        dataset,
                        method,
                        seed,
                        args.tasks,
                        overrides,
                        meta_loss=meta_loss,
                        current_loss="hinge" if task_type == "classification" else "absolute",
                        bounds=bool(args.bounds and method == "aklo" and dataset in {"syn1", "syn2", "syn3", "syn4"}),
                        R=None,
                        tau=None,
                        wandb_enabled=not args.no_wandb,
                        extra={"meta_loss_arm": meta_loss, "method_arm": method},
                        run_suffix=f"arm{meta_loss}",
                    )
    return 0


def _e9_confidence(args: argparse.Namespace) -> int:
    """Run the per-sample confidence-bin experiment for E9."""
    datasets = args.datasets.split(",")
    seeds = _seeds(args.seeds)
    for dataset in datasets:
        task_type = load_yaml(ROOT / "configs" / "data" / f"{dataset}.yaml")[
            "task_type"
        ]
        for meta_loss in args.meta_losses.split(","):
            if task_type != "classification" and meta_loss == "hinge":
                continue
            for seed in seeds:
                run_one(
                    "e9_confidence",
                    dataset,
                    "aklo",
                    seed,
                    args.tasks,
                    {"meta_loss": meta_loss},
                    meta_loss=meta_loss,
                    current_loss="hinge" if task_type == "classification" else "absolute",
                    bounds=False,
                    R=None,
                    tau=None,
                    wandb_enabled=not args.no_wandb,
                    extra={"confidence_arm": meta_loss},
                    run_suffix=f"confidence{meta_loss}",
                )
    return 0


def _lambda_theorem(K: float, m: int, R: float = 1.0) -> float:
    """Return the theorem's lambda for a given Lipschitz constant and horizon."""
    return (K / R) * math.sqrt((math.log(m) + 1.0) / m)


def _e10_factorial(args: argparse.Namespace) -> int:
    """Run the 4-factor E10 factorial (projection, lambda, eta, meta loss)."""
    datasets = args.datasets.split(",")
    seeds = _seeds(args.seeds)
    meta_losses = ("squared", "clipped_squared", "hinge")
    for dataset in datasets:
        data_config = load_yaml(ROOT / "configs" / "data" / f"{dataset}.yaml")
        stream = load_dataset(dataset, data_config, 0, root=ROOT)
        stream = prepare_stream(stream, seeds[0])
        if args.tasks is not None:
            stream.tasks = stream.tasks[: args.tasks]
        K = max(_max_row_norm(task.X_train) for task in stream.tasks)
        # m_t is the per-task training-set size, not the number of tasks.
        m = max(task.n_train for task in stream.tasks)
        lam = _lambda_theorem(K, int(m), R=1.0)
        for projection in (False, True):
            for lambda_theorem in (False, True):
                for inverse_eta in (False, True):
                    for meta_loss in meta_losses:
                        cell = (
                            f"P{int(projection)}-L{int(lambda_theorem)}"
                            f"-H{int(inverse_eta)}-B{meta_loss}"
                        )
                        for seed in seeds:
                            run_one(
                                "e10_factorial",
                                dataset,
                                "aklo",
                                seed,
                                args.tasks,
                                {
                                    "project_radius": 1.0 if projection else None,
                                    "lambda": lam if lambda_theorem else 0.001,
                                    "eta_schedule": "inverse" if inverse_eta else "constant",
                                    "eta_scale": lam if inverse_eta else None,
                                    "meta_loss": meta_loss,
                                },
                                meta_loss=meta_loss,
                                current_loss="hinge",
                                bounds=True,
                                R=1.0,
                                tau=None,
                                wandb_enabled=not args.no_wandb,
                                extra={
                                    "P": projection,
                                    "L": lambda_theorem,
                                    "H": inverse_eta,
                                    "B": meta_loss,
                                    "cell": cell,
                                    "lambda_thm": lam,
                                },
                                run_suffix=cell,
                            )
    return 0


def _e10_rsweep(args: argparse.Namespace) -> int:
    """Run the theorem-faithful R sweep used by the R-sweep figure."""
    datasets = args.datasets.split(",")
    seeds = _seeds(args.seeds)
    radii = _floats(args.radii)
    for dataset in datasets:
        data_config = load_yaml(ROOT / "configs" / "data" / f"{dataset}.yaml")
        stream = load_dataset(dataset, data_config, 0, root=ROOT)
        stream = prepare_stream(stream, seeds[0])
        if args.tasks is not None:
            stream.tasks = stream.tasks[: args.tasks]
        K = max(_max_row_norm(task.X_train) for task in stream.tasks)
        # m_t is the per-task training-set size, not the number of tasks.
        m = max(task.n_train for task in stream.tasks)
        lam = _lambda_theorem(K, int(m), R=1.0)
        for radius in radii:
            for seed in seeds:
                run_one(
                    "e10_rsweep",
                    dataset,
                    "aklo",
                    seed,
                    args.tasks,
                    {
                        "project_radius": float(radius),
                        "lambda": lam,
                        "eta_schedule": "inverse",
                        "eta_scale": lam,
                        "meta_loss": "clipped_squared",
                    },
                    meta_loss="clipped_squared",
                    current_loss="hinge",
                    bounds=True,
                    R=float(radius),
                    tau=None,
                    wandb_enabled=not args.no_wandb,
                    extra={"R": float(radius), "lambda_thm": lam},
                    run_suffix=f"R{radius:g}",
                )
    return 0


def _e10_horizon(args: argparse.Namespace) -> int:
    """Run the horizon-mismatch sweep."""
    datasets = args.datasets.split(",")
    seeds = _seeds(args.seeds)
    scales = _floats(args.scales)
    for dataset in datasets:
        task_type = load_yaml(ROOT / "configs" / "data" / f"{dataset}.yaml")[
            "task_type"
        ]
        for meta_loss in args.meta_losses.split(","):
            for scale in scales:
                for seed in seeds:
                    run_one(
                        "e10_horizon",
                        dataset,
                        "aklo",
                        seed,
                        args.tasks,
                        {
                            "epsilon_horizon_scale": float(scale),
                            "meta_loss": meta_loss,
                        },
                        meta_loss=meta_loss,
                        current_loss="hinge" if task_type == "classification" else "absolute",
                        bounds=False,
                        R=None,
                        tau=None,
                        wandb_enabled=not args.no_wandb,
                        extra={"horizon_scale": float(scale)},
                    )
    return 0


def _e10_theorem(args: argparse.Namespace) -> int:
    """Run the theorem-faithful schedule over the projection radius R."""
    datasets = args.datasets.split(",")
    seeds = _seeds(args.seeds)
    radii = _floats(args.radii)
    for dataset in datasets:
        data_config = load_yaml(ROOT / "configs" / "data" / f"{dataset}.yaml")
        task_type = data_config["task_type"]
        stream = load_dataset(dataset, data_config, 0, root=ROOT)
        stream = prepare_stream(stream, seeds[0])
        K = max(_max_row_norm(task.X_train) for task in stream.tasks)
        for radius in radii:
            for seed in seeds:
                run_one(
                    "e10_theorem",
                    dataset,
                    "aklo",
                    seed,
                    args.tasks,
                    {
                        "theorem_schedule": True,
                        "R": float(radius),
                        "project_radius": float(radius),
                        "lipschitz": float(K),
                        "meta_loss": "clipped_squared" if task_type == "classification" else "clipped_squared",
                    },
                    meta_loss="clipped_squared",
                    current_loss="hinge" if task_type == "classification" else "absolute",
                    bounds=True,
                    R=float(radius),
                    tau=None,
                    wandb_enabled=not args.no_wandb,
                    extra={"R": float(radius), "K": float(K)},
                )
    return 0


def _e10_ablation(args: argparse.Namespace) -> int:
    """Run the 2x2 loss x schedule ablation behind the theorem-faithful gap."""
    seeds = _seeds(args.seeds)
    data_config = load_yaml(ROOT / "configs" / "data" / "syn1.yaml")
    stream = load_dataset("syn1", data_config, 0, root=ROOT)
    stream = prepare_stream(stream, seeds[0])
    K = max(_max_row_norm(task.X_train) for task in stream.tasks)
    variants = [
        ("A_section6_squared", {"meta_loss": "squared"}, "squared"),
        ("B_section6_clipped", {"meta_loss": "clipped_squared"}, "clipped_squared"),
        (
            "C_theorem_squared",
            {
                "meta_loss": "squared",
                "theorem_lambda": True,
                "theorem_eta": True,
                "R": 1.0,
                "project_radius": 1.0,
                "lipschitz": float(K),
            },
            "squared",
        ),
        (
            "D_theorem_clipped",
            {
                "meta_loss": "clipped_squared",
                "theorem_lambda": True,
                "theorem_eta": True,
                "R": 1.0,
                "project_radius": 1.0,
                "lipschitz": float(K),
            },
            "clipped_squared",
        ),
        (
            "E_theorem_hinge",
            {
                "meta_loss": "hinge",
                "theorem_lambda": True,
                "theorem_eta": True,
                "R": 1.0,
                "project_radius": 1.0,
                "lipschitz": float(K),
            },
            "hinge",
        ),
    ]
    for name, overrides, meta_loss in variants:
        for seed in seeds:
            run_one(
                "e10_ablation",
                "syn1",
                "aklo",
                seed,
                args.tasks,
                overrides,
                meta_loss=meta_loss,
                current_loss="hinge",
                bounds=False,
                R=None,
                tau=None,
                wandb_enabled=not args.no_wandb,
                extra={"ablation": name, "K": float(K)},
                run_suffix=name,
            )
    return 0


def _e11(args: argparse.Namespace) -> int:
    """Run the AKLOMS cover, restart and timing diagnostics."""
    datasets = args.datasets.split(",")
    seeds = _seeds(args.seeds)
    taus = _floats(args.taus)
    restarts = [True, False] if args.restart_ablation else [True]
    for dataset in datasets:
        task_type = load_yaml(ROOT / "configs" / "data" / f"{dataset}.yaml")[
            "task_type"
        ]
        for meta_loss in args.meta_losses.split(","):
            for tau in taus:
                for restart in restarts:
                    for seed in seeds:
                        run_one(
                            "e11_timing" if args.timing else "e11_cover",
                            dataset,
                            "akloms",
                            seed,
                            args.tasks,
                            {
                                "tau": float(tau),
                                "restart": bool(restart),
                                "meta_loss": meta_loss,
                            },
                            meta_loss=meta_loss,
                            current_loss="hinge" if task_type == "classification" else "absolute",
                            bounds=bool(args.bounds and tau in {0.0, 0.1, 1.0}),
                            R=None,
                            tau=float(tau) if tau > 0.0 else None,
                            wandb_enabled=not args.no_wandb,
                            extra={
                                "tau": float(tau),
                                "restart": bool(restart),
                                "timing": bool(args.timing),
                            },
                            trace_members=not args.timing,
                            run_suffix="timing" if args.timing else "",
                        )
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse the subcommand and run the selected stage-2 experiment."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--datasets", default="syn1")
    common.add_argument("--seeds", default="0")
    common.add_argument("--tasks", type=int, default=50)
    common.add_argument("--no-wandb", action="store_true")
    common.add_argument("--bounds", action="store_true")

    e9 = sub.add_parser("e9", parents=[common])
    e9.add_argument("--meta-losses", default=None)

    e9_confidence = sub.add_parser("e9-confidence", parents=[common])
    e9_confidence.add_argument("--meta-losses", default="squared,hinge")

    factorial = sub.add_parser("e10-factorial", parents=[common])

    rsweep = sub.add_parser("e10-rsweep", parents=[common])
    rsweep.add_argument("--radii", default="1,2,5,10,25,45")

    horizon = sub.add_parser("e10-horizon", parents=[common])
    horizon.add_argument("--scales", default="0.25,0.5,1,2,4")
    horizon.add_argument("--meta-losses", default="squared")

    theorem = sub.add_parser("e10-theorem", parents=[common])
    theorem.add_argument("--radii", default="1,2,5,10,25,45")

    ablation = sub.add_parser("e10-ablation", parents=[common])

    e11 = sub.add_parser("e11", parents=[common])
    e11.add_argument("--taus", default="0,0.1,0.3,1,3,10,20,30,50,70,100")
    e11.add_argument("--restart-ablation", action="store_true")
    e11.add_argument("--timing", action="store_true")
    e11.add_argument("--meta-losses", default="squared")

    args = parser.parse_args(argv)
    if args.command == "e9":
        return _e9(args)
    if args.command == "e9-confidence":
        return _e9_confidence(args)
    if args.command == "e10-factorial":
        return _e10_factorial(args)
    if args.command == "e10-rsweep":
        return _e10_rsweep(args)
    if args.command == "e10-horizon":
        return _e10_horizon(args)
    if args.command == "e10-theorem":
        return _e10_theorem(args)
    if args.command == "e10-ablation":
        return _e10_ablation(args)
    return _e11(args)


if __name__ == "__main__":
    if "WANDB_MODE" not in os.environ:
        os.environ["WANDB_MODE"] = "offline"
    raise SystemExit(main())
