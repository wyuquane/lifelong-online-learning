"""Build the stage-2 critique tables and figures from local JSON results.

The script reads ``results/critique/<experiment>/*.json`` (written by
``scripts/run_critique.py``), aggregates the seeds, and writes:

* ``reports/critique/results.md`` — the numeric appendix;
* ``reports/critique/figures/*.png`` — poster-ready figures.

No W&B upload happens here; the run identifiers in the JSON point to the
offline run directories.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "critique"
OUTPUT = ROOT / "reports" / "critique"
FIGURES = OUTPUT / "figures"

for _stream in (sys.stdout, sys.stderr):
    _reconfigure = getattr(_stream, "reconfigure", None)
    if _reconfigure is not None:
        try:
            _reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass

METRICS = [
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
    "mean_alpha",
    "mean_epsilon",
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
    "restarts_mean",
    "cover_ratio_mean",
    "cover_seconds_mean",
    "meta_predict_seconds_mean",
    "train_seconds",
    "seconds_per_task",
]


def load_experiment(experiment: str) -> pd.DataFrame:
    """Load every JSON of one experiment into a flat dataframe."""
    rows: list[dict[str, Any]] = []
    for path in sorted((RESULTS / experiment).glob("*.json")):
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
        summary = payload.get("summary", {})
        extra = payload.get("extra", {})
        theory = summary.get("theory", {})
        row: dict[str, Any] = {
            "path": str(path),
            "experiment": payload.get("experiment"),
            "dataset": payload.get("dataset"),
            "method": payload.get("method"),
            "seed": payload.get("seed"),
            "meta_loss": payload.get("meta_loss"),
            "n_tasks": payload.get("n_tasks"),
            "task_type": payload.get("task_type"),
            "wandb_run_id": summary.get("wandb_run_id"),
            "wandb_run_dir": summary.get("wandb_run_dir"),
            "cover_mismatch": summary.get("cover_mismatch"),
            "tasks": summary.get("tasks", []),
        }
        for key in METRICS:
            row[key] = summary.get(key)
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
        ):
            row[f"theory_{key}"] = theory.get(key)
        for key, value in extra.items():
            row[f"extra_{key}"] = value
        rows.append(row)
    return pd.DataFrame(rows)


def _mean_std(frame: pd.DataFrame, keys: list[str], metric: str) -> pd.DataFrame:
    """Aggregate one metric to mean and sample standard deviation."""
    grouped = frame.groupby(keys, dropna=False)[metric].agg(["mean", "std", "count"])
    return grouped.reset_index()


def _fmt(value: Any, digits: int = 3, scale: float = 1.0) -> str:
    """Format a mean ± standard deviation cell."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "–"
    return f"{value * scale:.{digits}f}"


def _pivot_table(
    frame: pd.DataFrame,
    index: list[str],
    metric: str,
    scale: float = 1.0,
    digits: int = 3,
) -> pd.DataFrame:
    """Return a mean ± sd table for one metric."""
    grouped = frame.groupby(index, dropna=False)[metric].agg(["mean", "std"])
    grouped = grouped.reset_index()
    grouped[metric] = grouped.apply(
        lambda row: (
            f"{row['mean'] * scale:.{digits}f}"
            if pd.isna(row["std"])
            else f"{row['mean'] * scale:.{digits}f} ± {row['std'] * scale:.{digits}f}"
        ),
        axis=1,
    )
    return grouped[index + [metric]]


def _save_figure(name: str) -> Path:
    """Save the current matplotlib figure and close it."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / name
    plt.tight_layout()
    plt.savefig(path, dpi=220, bbox_inches="tight")
    plt.close()
    return path


def figure_e9(frame: pd.DataFrame) -> list[Path]:
    """Plot the surrogate, deployed and bound scales for the synthetic sets."""
    paths: list[Path] = []
    aklo = frame[(frame["method"] == "aklo") & (frame["dataset"].isin(["syn1", "syn2", "syn3", "syn4"]))]
    if aklo.empty:
        return paths
    grouped = aklo.groupby(["dataset", "meta_loss"], dropna=False).agg(
        ace=("ace_mean", "mean"),
        deployed=("deployed_loss_mean", "mean"),
        surrogate=("surrogate_mean", "mean"),
        bound=("bound_per_sample", "mean"),
    ).reset_index()
    datasets = list(grouped["dataset"].unique())
    ncols = min(4, len(datasets))
    nrows = int(math.ceil(len(datasets) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.0 * ncols, 3.6 * nrows), squeeze=False)
    for axis, dataset in zip(axes.ravel(), datasets):
        part = grouped[grouped["dataset"] == dataset]
        labels = list(part["meta_loss"])
        x = np.arange(len(labels))
        width = 0.2
        for offset, column, color, label in (
            (-1.5, "ace", "#2b6cb0", "ACE"),
            (-0.5, "deployed", "#38a169", "deployed loss"),
            (0.5, "surrogate", "#d69e2e", "surrogate"),
            (1.5, "bound", "#c53030", "bound / m"),
        ):
            values = part[column].to_numpy(dtype=float)
            axis.bar(x + offset * width, values, width=width, color=color, label=label)
        axis.set_yscale("log")
        axis.set_xticks(x)
        axis.set_xticklabels(labels, rotation=0)
        axis.set_title(dataset)
        axis.set_ylabel("loss per sample (log)")
        axis.grid(axis="y", alpha=0.25)
    for axis in axes.ravel()[len(datasets):]:
        axis.axis("off")
    handles, labels = axes.ravel()[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="lower center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, -0.06),
    )
    fig.suptitle("Theorem surrogate and bound versus the reported ACE", y=1.02)
    paths.append(_save_figure("e9_scale.png"))
    return paths


def figure_e9_scatter(frame: pd.DataFrame) -> list[Path]:
    """Plot per-task ACE against the theorem surrogate for syn1."""
    paths: list[Path] = []
    syn1 = frame[(frame["method"] == "aklo") & (frame["dataset"] == "syn1")]
    if syn1.empty:
        return paths
    arms = list(syn1["meta_loss"].dropna().unique())
    fig, axes = plt.subplots(1, len(arms), figsize=(4.6 * len(arms), 3.8), squeeze=False)
    for axis, arm in zip(axes.ravel(), arms):
        part = syn1[syn1["meta_loss"] == arm]
        records = []
        for tasks in part["tasks"]:
            if isinstance(tasks, list):
                records.extend(tasks)
        xs = np.array([record["ace"] for record in records], dtype=float)
        ys = np.array([record["surrogate"] for record in records], dtype=float)
        axis.scatter(xs, ys, s=14, alpha=0.55, color="#2b6cb0")
        axis.set_xlabel("per-task ACE (fraction)")
        axis.set_ylabel("per-task theorem surrogate")
        axis.set_yscale("log")
        axis.set_title(f"meta loss: {arm}")
        axis.grid(alpha=0.25)
        if len(xs) >= 3:
            rho = pd.Series(xs).corr(pd.Series(ys), method="spearman")
            axis.text(
                0.03,
                0.95,
                f"Spearman ρ = {rho:.2f}",
                transform=axis.transAxes,
                va="top",
            )
    fig.suptitle("Per-task surrogate does not order the reported error (syn1)", y=1.02)
    paths.append(_save_figure("e9_scatter.png"))
    return paths


def figure_e10_radius(frame: pd.DataFrame) -> list[Path]:
    """Plot the R trade-off for the theorem-faithful schedule."""
    paths: list[Path] = []
    if frame.empty:
        return paths
    frame = frame[frame["meta_loss"] == "clipped_squared"]
    if frame.empty:
        return paths
    grouped = frame.groupby(["dataset", "task_type", "extra_R"], dropna=False).agg(
        ace=("ace_mean", "mean"),
        bound=("bound_per_sample", "mean"),
    ).reset_index()
    datasets = list(grouped["dataset"].unique())
    fig, axes = plt.subplots(1, len(datasets), figsize=(5.0 * len(datasets), 3.8), squeeze=False)
    for axis, dataset in zip(axes.ravel(), datasets):
        part = grouped[grouped["dataset"] == dataset].sort_values("extra_R")
        scale = 100.0 if part["task_type"].iloc[0] == "classification" else 1.0
        axis.plot(part["extra_R"], part["ace"] * scale, marker="o", color="#2b6cb0", label="ACE")
        axis.set_xlabel("projection radius R")
        axis.set_ylabel("ACE (%)" if scale == 100.0 else "ACE", color="#2b6cb0")
        axis.grid(alpha=0.25)
        twin = axis.twinx()
        twin.plot(part["extra_R"], part["bound"], marker="s", color="#c53030", label="bound / m")
        twin.set_ylabel("theorem bound per sample", color="#c53030")
        twin.set_yscale("log")
        axis.set_title(dataset)
    fig.suptitle("Theorem-faithful schedule: accuracy and bound cannot be improved together", y=1.02)
    paths.append(_save_figure("e10_radius.png"))
    return paths


def figure_e10_ablation(frame: pd.DataFrame) -> list[Path]:
    """Plot the loss × schedule ablation on syn1."""
    paths: list[Path] = []
    if frame.empty:
        return paths
    grouped = frame.groupby("extra_ablation", dropna=False).agg(
        ace=("ace_mean", "mean")
    ).reset_index()
    order = [
        "A_section6_squared",
        "B_section6_clipped",
        "C_theorem_squared",
        "D_theorem_clipped",
        "E_theorem_hinge",
    ]
    grouped["order"] = grouped["extra_ablation"].map(
        {name: index for index, name in enumerate(order)}
    )
    grouped = grouped.sort_values("order")
    fig, axis = plt.subplots(figsize=(7.2, 3.8))
    axis.bar(
        grouped["extra_ablation"],
        grouped["ace"] * 100.0,
        color=["#718096", "#a0aec0", "#2b6cb0", "#63b3ed", "#38a169"],
    )
    axis.set_ylabel("ACE (%)")
    axis.set_title("The theorem's bounded loss and schedule cost accuracy (syn1)")
    axis.grid(axis="y", alpha=0.25)
    axis.tick_params(axis="x", rotation=20)
    for index, value in enumerate(grouped["ace"] * 100.0):
        axis.text(index, value + 0.4, f"{value:.1f}", ha="center", fontsize=9)
    paths.append(_save_figure("e10_ablation.png"))
    return paths


def figure_e11_cover(frame: pd.DataFrame) -> list[Path]:
    """Plot the cover ratio and ACE as a function of tau."""
    paths: list[Path] = []
    if frame.empty:
        return paths
    grouped = frame.groupby(["dataset", "meta_loss", "extra_tau"], dropna=False).agg(
        ace=("ace_mean", "mean"),
        cover=("cover_ratio_mean", "mean"),
    ).reset_index()
    datasets = list(grouped["dataset"].unique())
    fig, axes = plt.subplots(1, len(datasets), figsize=(5.0 * len(datasets), 3.8), squeeze=False)
    for axis, dataset in zip(axes.ravel(), datasets):
        part = grouped[grouped["dataset"] == dataset]
        for meta_loss, color in (("hinge", "#2b6cb0"), ("squared", "#c53030")):
            arm = part[part["meta_loss"] == meta_loss].sort_values("extra_tau")
            if arm.empty:
                continue
            axis.plot(
                arm["extra_tau"],
                arm["cover"] * 100.0,
                marker="o",
                color=color,
                label=f"cover ratio, {meta_loss}",
            )
            axis.plot(
                arm["extra_tau"],
                arm["ace"] * 100.0,
                marker="x",
                linestyle="--",
                color=color,
                alpha=0.7,
                label=f"ACE, {meta_loss}",
            )
        axis.set_xscale("symlog", linthresh=0.01)
        axis.set_xlabel("tau")
        axis.set_ylabel("percent")
        axis.set_title(dataset)
        axis.grid(alpha=0.25)
        axis.legend(fontsize=7, frameon=False)
    paths.append(_save_figure("e11_cover.png"))
    return paths


def figure_e11_time(frame: pd.DataFrame) -> list[Path]:
    """Plot the per-task runtime of the cover variants."""
    paths: list[Path] = []
    if frame.empty:
        return paths
    grouped = frame.groupby(["dataset", "extra_tau"], dropna=False).agg(
        time=("seconds_per_task", "mean")
    ).reset_index()
    datasets = list(grouped["dataset"].unique())
    fig, axes = plt.subplots(1, len(datasets), figsize=(5.0 * len(datasets), 3.6), squeeze=False)
    for axis, dataset in zip(axes.ravel(), datasets):
        part = grouped[grouped["dataset"] == dataset].sort_values("extra_tau")
        axis.plot(part["extra_tau"], part["time"], marker="o", color="#2b6cb0")
        axis.set_xscale("symlog", linthresh=0.01)
        axis.set_xlabel("tau")
        axis.set_ylabel("seconds per task")
        axis.set_title(dataset)
        axis.grid(alpha=0.25)
    paths.append(_save_figure("e11_time.png"))
    return paths


def _table(frame: pd.DataFrame, index: list[str], columns: list[tuple[str, str, float, int]]) -> str:
    """Render a Markdown table with mean ± sd cells for several metrics."""
    if frame.empty:
        return "_No data._\n"
    pieces = []
    for metric, label, scale, digits in columns:
        table = _pivot_table(frame, index, metric, scale=scale, digits=digits)
        table = table.rename(columns={metric: label})
        pieces.append(table)
    merged = pieces[0]
    for piece in pieces[1:]:
        merged = merged.merge(piece, on=index, how="outer")
    return merged.to_markdown(index=False) + "\n"


def build() -> None:
    """Load all experiments, write the Markdown appendix and figures."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)

    e9 = load_experiment("e9_surrogate")
    e10h = load_experiment("e10_horizon")
    e10t = load_experiment("e10_theorem")
    e10a = load_experiment("e10_ablation")
    e11 = load_experiment("e11_cover")
    e11t = load_experiment("e11_timing")

    # ITOL is duplicated across the two meta-loss arms; keep one copy.
    if not e9.empty:
        itol = e9[e9["method"] == "itol"].drop_duplicates(
            subset=["dataset", "seed"], keep="first"
        ).copy()
        itol["meta_loss"] = "n/a (no meta)"
        aklo = e9[e9["method"] == "aklo"]
        e9 = pd.concat([aklo, itol], ignore_index=True)

    figure_e9(e9)
    figure_e9_scatter(e9)
    figure_e10_radius(e10t)
    figure_e10_ablation(e10a)
    figure_e11_cover(e11)
    figure_e11_time(e11t)

    lines: list[str] = []
    lines.append("# Stage-2 critique: numerical appendix\n")
    lines.append(
        "Each experiment family is tracked by one W&B run; the run ids, local "
        "directories and URLs are in `wandb_runs.json`.  The six aggregate runs "
        "were synced to W&B; the per-configuration JSON records under "
        "`results/critique/` are the primary record.\n"
    )

    lines.append("## E9 — theorem surrogate versus deployed error\n")
    lines.append(
        "`ACE` is the paper's metric (0/1 for classification, absolute for "
        "regression).  `deployed` is the current loss of the mixed prediction; "
        "`committee` is the Jensen-weighted loss of the two components; "
        "`surrogate` is the theorem's `alpha * e_meta + (1-alpha) * l_current`; "
        "`bound/m` is the proof reading of Theorem 1 per observation.  "
        "`AUC` is the probability that a higher per-sample loss ranks a sample "
        "with a deployed error above one without it; 0.5 is chance.\n"
    )
    if not e9.empty:
        classification = e9[e9["task_type"] == "classification"]
        regression = e9[e9["task_type"] == "regression"]
        lines.append("### Classification\n")
        lines.append(
            _table(
                classification,
                ["dataset", "method", "meta_loss"],
                [
                    ("ace_mean", "ACE", 100.0, 2),
                    ("deployed_loss_mean", "deployed", 1.0, 2),
                    ("component_loss_mean", "committee", 1.0, 2),
                    ("surrogate_mean", "surrogate", 1.0, 2),
                    ("bound_per_sample", "bound/m", 1.0, 2),
                    ("surrogate_over_ace", "surrogate/ACE", 1.0, 1),
                    ("bound_over_ace", "bound/ACE", 1.0, 1),
                    ("bound_over_trivial", "bound/trivial", 1.0, 1),
                    ("surrogate_auc", "surrogate AUC", 1.0, 3),
                    ("meta_loss_fraction_above_one", "frac e>1", 1.0, 3),
                    ("beta_e2_over_e_mean", "beta e2/e", 1.0, 1),
                    ("meta_regret_over_bound", "regret/bound", 1.0, 1),
                    ("theory_fraction_ce_le_bound_proof", "bound coverage", 1.0, 3),
                ],
            )
        )
        lines.append("### Regression\n")
        lines.append(
            _table(
                regression,
                ["dataset", "method", "meta_loss"],
                [
                    ("ace_mean", "ACE", 1.0, 2),
                    ("deployed_loss_mean", "deployed", 1.0, 2),
                    ("component_loss_mean", "committee", 1.0, 2),
                    ("surrogate_mean", "surrogate", 1.0, 2),
                    ("bound_per_sample", "bound/m", 1.0, 2),
                    ("surrogate_over_ace", "surrogate/ACE", 1.0, 1),
                    ("bound_over_ace", "bound/ACE", 1.0, 1),
                    ("bound_over_trivial", "bound/trivial", 1.0, 1),
                    ("meta_loss_fraction_above_one", "frac e>1", 1.0, 3),
                    ("theory_fraction_ce_le_bound_proof", "bound coverage", 1.0, 3),
                ],
            )
        )

    lines.append("## E10 — horizon and theorem-faithful schedule\n")
    lines.append(
        "`horizon_scale` multiplies the true `m_t` in the epsilon schedule.  "
        "A correct anytime algorithm should not need the true value.  "
        "The theorem-faithful run projects onto `||w|| <= R`, uses "
        "`eta_i = 1/(i lambda)` and a bounded (`clipped_squared`) meta loss.\n"
    )
    if not e10h.empty:
        lines.append("### Horizon mismatch\n")
        for label, part in (
            ("Classification", e10h[e10h["task_type"] == "classification"]),
            ("Regression", e10h[e10h["task_type"] == "regression"]),
        ):
            if part.empty:
                continue
            scale = 100.0 if label == "Classification" else 1.0
            lines.append(f"**{label}**\n")
            lines.append(
                _table(
                    part,
                    ["dataset", "meta_loss", "extra_horizon_scale"],
                    [
                        ("ace_mean", "ACE", scale, 2),
                        ("surrogate_mean", "surrogate", 1.0, 2),
                        ("mean_epsilon", "epsilon", 1.0, 3),
                    ],
                )
            )
    if not e10t.empty:
        lines.append("### Projection radius R\n")
        for label, part in (
            ("Classification", e10t[e10t["task_type"] == "classification"]),
            ("Regression", e10t[e10t["task_type"] == "regression"]),
        ):
            if part.empty:
                continue
            scale = 100.0 if label == "Classification" else 1.0
            lines.append(f"**{label}**\n")
            lines.append(
                _table(
                    part,
                    ["dataset", "meta_loss", "extra_R"],
                    [
                        ("ace_mean", "ACE", scale, 2),
                        ("bound_per_sample", "bound/m", 1.0, 2),
                        ("bound_over_ace", "bound/ACE", 1.0, 1),
                        ("theory_fraction_ce_le_bound_proof", "coverage", 1.0, 3),
                    ],
                )
            )
    if not e10a.empty:
        lines.append("### Loss × schedule ablation (syn1)\n")
        lines.append(
            _table(
                e10a,
                ["extra_ablation"],
                [
                    ("ace_mean", "ACE", 100.0, 2),
                    ("surrogate_mean", "surrogate", 1.0, 2),
                ],
            )
        )

    lines.append("## E11 — AKLOMS cover, restarts and runtime\n")
    if not e11.empty:
        lines.append(
            _table(
                e11,
                ["dataset", "meta_loss", "extra_tau", "extra_restart"],
                [
                    ("ace_mean", "ACE", 100.0, 2),
                    ("cover_ratio_mean", "cover ratio", 1.0, 3),
                    ("theory_corollary_1_2_median_ratio_cover_size", "C1.2 / CE", 1.0, 2),
                    ("theory_median_ratio_proof", "T1 / CE", 1.0, 2),
                    ("restarts_mean", "restarts", 1.0, 2),
                    ("cover_seconds_mean", "cover s", 1.0, 4),
                ],
            )
        )
        lines.append("### Prediction-space cover versus loss-space packing\n")
        mismatch_rows = []
        for _, row in e11.iterrows():
            if row.get("extra_restart") is not True:
                continue
            mismatch = row.get("cover_mismatch")
            if isinstance(mismatch, dict):
                mismatch_rows.append(
                    {
                        "dataset": row["dataset"],
                        "meta_loss": row["meta_loss"],
                        "tau": row["extra_tau"],
                        "prediction_cover": mismatch.get("prediction_cover_mean"),
                        "prediction_packing_2tau": mismatch.get("prediction_packing_2tau_mean"),
                        "loss_packing_2tau": mismatch.get("loss_packing_2tau_mean"),
                        "close_but_loss_far": mismatch.get("prediction_close_loss_far_fraction_mean"),
                    }
                )
        if mismatch_rows:
            mismatch_frame = pd.DataFrame(mismatch_rows)
            mismatch_frame = (
                mismatch_frame.groupby(
                    ["dataset", "meta_loss", "tau"], as_index=False
                )
                .mean(numeric_only=True)
                .sort_values(["dataset", "meta_loss", "tau"])
            )
            for column in (
                "prediction_cover",
                "prediction_packing_2tau",
                "loss_packing_2tau",
            ):
                mismatch_frame[column] = mismatch_frame[column].map(
                    lambda value: f"{value:.1f}"
                )
            mismatch_frame["close_but_loss_far"] = mismatch_frame[
                "close_but_loss_far"
            ].map(lambda value: f"{value:.3f}")
            lines.append(mismatch_frame.to_markdown(index=False) + "\n")
    if not e11t.empty:
        lines.append("### Timing (no member tracing)\n")
        lines.append(
            _table(
                e11t,
                ["dataset", "extra_tau"],
                [
                    ("seconds_per_task", "s/task", 1.0, 3),
                    ("cover_ratio_mean", "cover ratio", 1.0, 3),
                    ("cover_seconds_mean", "cover s", 1.0, 4),
                ],
            )
        )

    lines.append("## Run inventory\n")
    inventory = []
    for name, frame in (
        ("e9_surrogate", e9),
        ("e10_horizon", e10h),
        ("e10_theorem", e10t),
        ("e10_ablation", e10a),
        ("e11_cover", e11),
        ("e11_timing", e11t),
    ):
        if frame.empty:
            inventory.append({"experiment": name, "runs": 0, "seeds": "–"})
        else:
            inventory.append(
                {
                    "experiment": name,
                    "runs": len(frame),
                    "seeds": f"{int(frame['seed'].min())}–{int(frame['seed'].max())}",
                    "datasets": ", ".join(sorted(frame["dataset"].dropna().unique())),
                }
            )
    lines.append(pd.DataFrame(inventory).to_markdown(index=False) + "\n")

    (OUTPUT / "results.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUTPUT / 'results.md'}")
    for path in sorted(FIGURES.glob("*.png")):
        print(f"  figure: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
