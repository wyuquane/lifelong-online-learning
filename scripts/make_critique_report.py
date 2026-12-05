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
from matplotlib.ticker import FuncFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
RESULTS = ROOT / "results" / "critique"
OUTPUT = ROOT / "reports" / "critique"
FIGURES = OUTPUT / "figures"

from aklo.critique import shapley_values  # noqa: E402


def _vn_number(value: float, decimals: int = 0) -> str:
    """Format a number with a decimal comma and dot thousands separators."""
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def _vn_signed(value: float, decimals: int = 1) -> str:
    """Format a signed number with Vietnamese separators."""
    text = f"{value:+,.{decimals}f}"
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def _format_log_tick(value: float, _position: int | None = None) -> str:
    """Format one logarithmic tick with Vietnamese separators."""
    if value == 0:
        return "0"
    magnitude = abs(value)
    if magnitude >= 1:
        decimals = 0
    elif magnitude >= 0.1:
        decimals = 1
    elif magnitude >= 0.01:
        decimals = 2
    else:
        decimals = max(3, int(math.ceil(-math.log10(magnitude))))
    return _vn_number(value, decimals)


def _vn_ticks(decimals: int) -> FuncFormatter:
    """Return a Vietnamese-separator formatter for linear ticks."""
    return FuncFormatter(lambda value, _position: _vn_number(value, decimals))


def _vn_log_ticks() -> FuncFormatter:
    """Return a Vietnamese-separator formatter for logarithmic ticks."""
    return FuncFormatter(_format_log_tick)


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
            "confidence_bins": summary.get("confidence_bins", []),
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
    try:
        plt.savefig(path, dpi=220, bbox_inches="tight")
    except OSError as error:
        # A previewer can keep an existing PNG open on Windows.  Fall back to
        # a sibling file instead of aborting the whole report.
        fallback = path.with_name(f"{path.stem}_new{path.suffix}")
        plt.savefig(fallback, dpi=220, bbox_inches="tight")
        print(f"[warn] could not overwrite {path} ({error}); wrote {fallback}")
        path = fallback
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
        axis.yaxis.set_major_formatter(_vn_log_ticks())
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


def figure_e9_scale_syn1(frame: pd.DataFrame) -> list[Path]:
    """Plot the syn1-only scale comparison used on the poster."""
    paths: list[Path] = []
    syn1 = frame[(frame["method"] == "aklo") & (frame["dataset"] == "syn1")]
    if syn1.empty:
        return paths
    grouped = (
        syn1.groupby("meta_loss", dropna=False)
        .agg(
            ace=("ace_mean", "mean"),
            deployed=("deployed_loss_mean", "mean"),
            surrogate=("surrogate_mean", "mean"),
            bound=("bound_per_sample", "mean"),
        )
        .reindex(["hinge", "squared"])
        .dropna(how="all")
    )
    if grouped.empty:
        return paths
    fig, axis = plt.subplots(figsize=(7.8, 4.5))
    x = np.arange(len(grouped), dtype=float)
    width = 0.2
    containers: dict[str, Any] = {}
    for offset, column, color, label in (
        (-1.5, "ace", "#2b6cb0", "ACE"),
        (-0.5, "deployed", "#38a169", "Mất mát hỗn hợp"),
        (0.5, "surrogate", "#d69e2e", "Surrogate $CE_t / m_t$"),
        (1.5, "bound", "#c53030", "Bound / mẫu"),
    ):
        containers[label] = axis.bar(
            x + offset * width,
            grouped[column].to_numpy(dtype=float),
            width=width,
            color=color,
            label=label,
        )
    for label, bars in containers.items():
        for bar in bars:
            height = float(bar.get_height())
            if label == "ACE":
                text = f"{_vn_number(height * 100.0, 1)}%"
            elif height >= 100:
                text = _vn_number(height, 0)
            else:
                text = _vn_number(height, 1)
            axis.text(
                bar.get_x() + bar.get_width() / 2.0,
                height * 1.08,
                text,
                ha="center",
                va="bottom",
                fontsize=7.5,
            )
    axis.set_yscale("log")
    axis.yaxis.set_major_formatter(_vn_log_ticks())
    axis.set_xticks(x)
    axis.set_xticklabels(
        ["Hinge" if loss == "hinge" else "Bình phương" for loss in grouped.index],
        fontsize=11,
    )
    axis.set_ylabel("Giá trị mỗi mẫu (thang log)", fontsize=10)
    axis.set_title(
        "syn1: định lý chặn surrogate và bound, không chặn ACE",
        fontsize=12,
    )
    axis.grid(axis="y", which="major", alpha=0.25)
    axis.grid(axis="y", which="minor", alpha=0.08)
    axis.set_axisbelow(True)
    if {"hinge", "squared"}.issubset(grouped.index):
        ratios = syn1.groupby("meta_loss")["bound_over_ace"].mean()
        squared_text = f"{ratios.loc['squared']:,.0f}".replace(",", ".")
        hinge_text = f"{ratios.loc['hinge']:.1f}".replace(".", ",")
        axis.text(
            0.02,
            0.97,
            f"Bound/ACE: {squared_text}× (bình phương)\n"
            f"{hinge_text}× (hinge)\n"
            "ACE là tỉ lệ 0–1; nhãn hiển thị %.",
            transform=axis.transAxes,
            va="top",
            fontsize=8.5,
            color="#4a5568",
        )
    handles, labels = axis.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="lower center",
        ncol=4,
        frameon=False,
        fontsize=9,
        bbox_to_anchor=(0.5, -0.02),
    )
    fig.subplots_adjust(left=0.12, right=0.98, bottom=0.2, top=0.9)
    paths.append(_save_figure("e9_scale_syn1.png"))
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
        axis.xaxis.set_major_formatter(_vn_ticks(2))
        axis.yaxis.set_major_formatter(_vn_log_ticks())
        axis.set_title(f"meta loss: {arm}")
        axis.grid(alpha=0.25)
        if len(xs) >= 3:
            rho = pd.Series(xs).corr(pd.Series(ys), method="spearman")
            axis.text(
                0.03,
                0.95,
                f"Spearman ρ = {_vn_number(rho, 2)}",
                transform=axis.transAxes,
                va="top",
            )
    fig.suptitle("Per-task surrogate does not order the reported error (syn1)", y=1.02)
    paths.append(_save_figure("e9_scatter.png"))
    return paths


def _confidence_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Flatten per-run confidence-bin summaries into one dataframe."""
    records: list[dict[str, Any]] = []
    for _, row in frame.iterrows():
        bins = row.get("confidence_bins")
        if not isinstance(bins, list):
            continue
        for entry in bins:
            records.append(
                {
                    "dataset": row["dataset"],
                    "meta_loss": row["meta_loss"],
                    "seed": row["seed"],
                    **entry,
                }
            )
    return pd.DataFrame(records)


def figure_e9_confidence(frame: pd.DataFrame) -> list[Path]:
    """Plot ACE and CE against the meta-prediction confidence decile."""
    paths: list[Path] = []
    if frame.empty:
        return paths
    bins = _confidence_frame(frame)
    if bins.empty:
        return paths
    grouped = (
        bins.groupby(["dataset", "meta_loss", "bin"], as_index=False)
        .agg(
            mean_abs_meta=("mean_abs_meta", "mean"),
            mean_ace=("mean_ace", "mean"),
            mean_ce=("mean_ce", "mean"),
        )
    )
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 3.8))
    colors = {"squared": "#c53030", "hinge": "#2b6cb0"}
    linestyles = {"syn1": "-", "syn2": "--"}
    for meta_loss in ("squared", "hinge"):
        for dataset in ("syn1", "syn2"):
            part = grouped[
                (grouped["meta_loss"] == meta_loss)
                & (grouped["dataset"] == dataset)
            ].sort_values("bin")
            if part.empty:
                continue
            x = part["bin"].to_numpy(dtype=float) + 1.0
            label = f"{dataset} / {meta_loss}"
            axes[0].plot(
                x,
                part["mean_ace"] * 100.0,
                marker="o",
                color=colors[meta_loss],
                linestyle=linestyles[dataset],
                label=label,
            )
            axes[1].plot(
                x,
                part["mean_ce"],
                marker="o",
                color=colors[meta_loss],
                linestyle=linestyles[dataset],
                label=label,
            )
    axes[0].set_xlabel("decile độ tự tin của siêu dự báo (1 = thấp nhất)")
    axes[0].set_ylabel("ACE (%)")
    axes[0].set_title("ACE: giảm trên syn1, phẳng trên syn2 đối kháng")
    axes[0].yaxis.set_major_formatter(_vn_ticks(0))
    axes[0].grid(alpha=0.25)
    axes[1].set_xlabel("decile độ tự tin của siêu dự báo (1 = thấp nhất)")
    axes[1].set_ylabel("CE trung bình (thang log)")
    axes[1].set_yscale("log")
    axes[1].yaxis.set_major_formatter(_vn_log_ticks())
    axes[1].set_title("CE: bình phương bùng nổ, hinge tăng nhẹ")
    axes[1].grid(alpha=0.25)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, 1.08),
        fontsize=8,
    )
    fig.suptitle("Nghịch lý tự tin: định lý phạt độ lớn, không phạt dấu", y=1.15)
    fig.subplots_adjust(top=0.82)
    paths.append(_save_figure("e9_confidence.png"))
    return paths


def _anatomy_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Aggregate the bound components per dataset and meta loss."""
    records: list[dict[str, Any]] = []
    for (dataset, meta_loss), part in frame.groupby(["dataset", "meta_loss"]):
        expert, current, regret, bound, ce, ace = [], [], [], [], [], []
        m = []
        for tasks in part["tasks"]:
            if not isinstance(tasks, list):
                continue
            for task in tasks:
                if task.get("bound_proof") is None:
                    continue
                expert_value = task.get("expert_term")
                if expert_value is None:
                    expert_value = task.get("expert_loss")
                current_value = task.get("current_term")
                if current_value is None:
                    current_value = task.get("current_oracle_loss")
                regret_value = None
                if (
                    task.get("regret_expert") is not None
                    and task.get("regret_current") is not None
                ):
                    regret_value = float(task["regret_expert"]) + float(
                        task["regret_current"]
                    )
                bound_value = task.get("bound_proof")
                ce_value = task.get("ce")
                if any(
                    value is None or not np.isfinite(float(value))
                    for value in (
                        expert_value,
                        current_value,
                        bound_value,
                        ce_value,
                    )
                ):
                    continue
                if regret_value is None or not np.isfinite(float(regret_value)):
                    regret_value = max(
                        float(bound_value)
                        - float(expert_value)
                        - float(current_value),
                        0.0,
                    )
                expert.append(float(expert_value))
                current.append(float(current_value))
                regret.append(float(regret_value))
                bound.append(float(bound_value))
                ce.append(float(ce_value))
                ace.append(float(task["ace"]))
                m.append(float(task["m"]))
        if not bound:
            continue
        n = float(np.mean(m))
        expert_mean = float(np.mean(expert))
        current_mean = float(np.mean(current))
        bound_mean = float(np.mean(bound))
        regret_mean = float(np.mean(regret))
        records.append(
            {
                "dataset": dataset,
                "meta_loss": meta_loss,
                "expert": expert_mean,
                "current": current_mean,
                "regret": regret_mean,
                "bound": bound_mean,
                "ce": float(np.mean(ce)),
                "ace": float(np.mean(ace)),
                "m": n,
            }
        )
    return pd.DataFrame(records)


def figure_e9_anatomy(frame: pd.DataFrame) -> list[Path]:
    """Plot which oracle term dominates the theorem's bound."""
    paths: list[Path] = []
    anatomy = _anatomy_frame(frame)
    if anatomy.empty:
        return paths
    anatomy = anatomy[anatomy["dataset"].isin(["syn1", "syn2"])]
    if anatomy.empty:
        return paths
    order = [
        ("syn1", "hinge"),
        ("syn1", "squared"),
        ("syn2", "hinge"),
        ("syn2", "squared"),
    ]
    anatomy["order"] = anatomy.apply(
        lambda row: order.index((row["dataset"], row["meta_loss"]))
        if (row["dataset"], row["meta_loss"]) in order
        else 99,
        axis=1,
    )
    anatomy = anatomy.sort_values("order")
    labels = [
        f"{row.dataset} / {row.meta_loss}" for row in anatomy.itertuples()
    ]
    total = anatomy["expert"] + anatomy["current"] + anatomy["regret"]
    shares = {
        "expert": anatomy["expert"] / total,
        "current": anatomy["current"] / total,
        "regret": anatomy["regret"] / total,
    }
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 3.8))
    colors = {
        "expert": "#2b6cb0",
        "current": "#38a169",
        "regret": "#d69e2e",
    }
    left = np.zeros(len(anatomy))
    for key in ("expert", "current", "regret"):
        values = shares[key].to_numpy(dtype=float) * 100.0
        axes[0].barh(
            labels,
            values,
            left=left,
            color=colors[key],
            label=key,
        )
        left += values
    for index, row in enumerate(anatomy.itertuples()):
        axes[0].text(
            101.0,
            index,
            f"expert {_vn_number(shares['expert'].iloc[index] * 100, 2)}%",
            va="center",
            fontsize=8,
        )
    axes[0].set_xlim(0, 135)
    axes[0].xaxis.set_major_formatter(_vn_ticks(0))
    axes[0].set_xlabel("tỉ lệ phần trăm của bound")
    axes[0].set_title("Thành phần bound")
    axes[0].grid(axis="x", alpha=0.25)

    m = anatomy["m"].to_numpy(dtype=float)
    series = {
        "expert oracle / m": anatomy["expert"].to_numpy(dtype=float) / m,
        "current oracle / m": anatomy["current"].to_numpy(dtype=float) / m,
        "regret / m": anatomy["regret"].to_numpy(dtype=float) / m,
        "ACE": anatomy["ace"].to_numpy(dtype=float),
    }
    x = np.arange(len(anatomy))
    width = 0.2
    for offset, (label, values) in zip(
        (-1.5, -0.5, 0.5, 1.5), series.items()
    ):
        axes[1].bar(
            x + offset * width,
            np.maximum(values, 1e-12),
            width=width,
            label=label,
        )
    axes[1].set_yscale("log")
    axes[1].yaxis.set_major_formatter(_vn_log_ticks())
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels, rotation=20, ha="right")
    axes[1].set_ylabel("giá trị mỗi mẫu (log)")
    axes[1].set_title("Quy mô tuyệt đối")
    axes[1].legend(frameon=False, fontsize=7)
    axes[1].grid(axis="y", alpha=0.25)
    fig.suptitle(
        "Giải phẫu bound: oracle hay regret chi phối, không phải ACE",
        y=1.02,
    )
    paths.append(_save_figure("e9_anatomy.png"))
    return paths


def _factorial_cells(frame: pd.DataFrame, dataset: str = "syn1") -> pd.DataFrame:
    """Return one row per factorial cell with mean ACE and bound metrics."""
    part = frame[frame["dataset"] == dataset].copy()
    if part.empty:
        return part
    part["cell"] = part["extra_cell"]
    grouped = (
        part.groupby("cell", as_index=False)
        .agg(
            ace=("ace_mean", "mean"),
            bound=("bound_per_sample", "mean"),
            coverage=("theory_fraction_ce_le_bound_proof", "mean"),
            meta_loss=("meta_loss", "first"),
            P=("extra_P", "first"),
            L=("extra_L", "first"),
            H=("extra_H", "first"),
        )
    )
    return grouped


def _shapley_table(frame: pd.DataFrame, dataset: str = "syn1") -> tuple[pd.DataFrame, float, float]:
    """Compute per-seed Shapley values for the four binary factors."""
    part = frame[
        (frame["dataset"] == dataset)
        & (frame["meta_loss"].isin(["squared", "clipped_squared"]))
    ]
    rows: list[dict[str, Any]] = []
    baseline_values: list[float] = []
    full_values: list[float] = []
    for seed, group in part.groupby("seed"):
        values: dict[tuple[int, ...], float] = {}
        for _, row in group.iterrows():
            key = (
                int(bool(row["extra_P"])),
                int(bool(row["extra_L"])),
                int(bool(row["extra_H"])),
                1 if row["meta_loss"] == "clipped_squared" else 0,
            )
            values[key] = float(row["ace_mean"])
        if len(values) != 16:
            continue
        phi = shapley_values(values, 4)
        rows.append(
            {
                "seed": seed,
                "P": phi[0] * 100.0,
                "L": phi[1] * 100.0,
                "H": phi[2] * 100.0,
                "B": phi[3] * 100.0,
            }
        )
        baseline_values.append(values[(0, 0, 0, 0)] * 100.0)
        full_values.append(values[(1, 1, 1, 1)] * 100.0)
    return (
        pd.DataFrame(rows),
        float(np.mean(baseline_values)) if baseline_values else float("nan"),
        float(np.mean(full_values)) if full_values else float("nan"),
    )


def figure_e10_shapley(frame: pd.DataFrame) -> list[Path]:
    """Plot the exact Shapley attribution of the paper-to-theorem ACE gap."""
    paths: list[Path] = []
    if frame.empty:
        return paths
    table, baseline, full = _shapley_table(frame)
    if table.empty:
        return paths
    factors = ["P", "L", "H", "B"]
    labels = {
        "P": "Chiếu R",
        "L": "λ",
        "H": "Lịch η",
        "B": "Loss bị chặn",
    }
    means = [table[factor].mean() for factor in factors]
    errors = [table[factor].std(ddof=1) for factor in factors]
    fig, axis = plt.subplots(figsize=(7.2, 3.8))
    x = np.arange(len(factors))
    axis.bar(
        x,
        means,
        yerr=errors,
        capsize=4,
        color=["#2b6cb0", "#805ad5", "#dd6b20", "#38a169"],
    )
    axis.axhline(0.0, color="black", linewidth=0.8)
    axis.set_xticks(x)
    axis.set_xticklabels([labels[factor] for factor in factors])
    axis.set_ylabel("Đóng góp vào ACE (điểm %)")
    axis.yaxis.set_major_formatter(_vn_ticks(0))
    axis.set_title(
        "Shapley: mỗi giả thiết cộng thêm bao nhiêu điểm ACE (syn1)"
    )
    axis.grid(axis="y", alpha=0.25)
    for index, value in enumerate(means):
        axis.text(
            index + 0.43,
            value,
            _vn_signed(value, 1),
            ha="left",
            va="center",
            fontsize=9,
        )
    axis.set_xlim(-0.55, 3.95)
    axis.text(
        0.02,
        0.95,
        f"Baseline {_vn_number(baseline, 1)}% → theorem {_vn_number(full, 1)}%\n"
        f"Tổng 4 Shapley = {_vn_signed(full - baseline, 1)} điểm",
        transform=axis.transAxes,
        va="top",
        fontsize=8,
    )
    part = frame[frame["dataset"] == "syn1"]
    pivot = part.pivot_table(
        index=["extra_P", "extra_L", "extra_H", "seed"],
        columns="meta_loss",
        values="ace_mean",
    ).reset_index()
    if {"hinge", "squared"}.issubset(pivot.columns):
        pivot["diff"] = pivot["hinge"] - pivot["squared"]
        constant = pivot[~pivot["extra_H"].astype(bool)]["diff"].mean() * 100.0
        decay = pivot[pivot["extra_H"].astype(bool)]["diff"].mean() * 100.0
        axis.text(
            0.98,
            0.05,
            "Hinge vs squared (đối chứng):\n"
            f"η hằng: {_vn_signed(constant, 1)} điểm\n"
            f"η giãn: {_vn_signed(decay, 1)} điểm",
            transform=axis.transAxes,
            ha="right",
            va="bottom",
            fontsize=7,
        )
    paths.append(_save_figure("e10_shapley.png"))
    return paths


def _config_label(row: pd.Series) -> str:
    """Format one factorial cell as a compact human-readable label."""
    loss = str(row["meta_loss"]).replace("clipped_squared", "clipped")
    label = f"P{int(row['P'])}·L{int(row['L'])}·H{int(row['H'])} · {loss}"
    return label


def figure_e10_tradeoff(factorial: pd.DataFrame) -> list[Path]:
    """Paired dot plot of ACE and bound for the coverage-valid configurations."""
    paths: list[Path] = []
    if factorial.empty:
        return paths
    cells = _factorial_cells(factorial)
    if cells.empty:
        return paths
    valid = cells[cells["coverage"] >= 0.999].copy()
    if valid.empty:
        return paths
    best = valid.loc[valid["ace"].idxmin()]
    rows = valid.sort_values("ace", ascending=True).reset_index(drop=True)
    colors = {
        "squared": "#2b6cb0",
        "clipped_squared": "#dd6b20",
        "hinge": "#2f855a",
    }
    fig, (axis_ace, axis_bound) = plt.subplots(
        1,
        2,
        sharey=True,
        figsize=(10.8, 5.0),
        gridspec_kw={"width_ratios": [1.0, 1.0]},
    )
    y_positions = np.arange(len(rows), dtype=float)
    labels: list[str] = []
    for y, row in zip(y_positions, rows.itertuples()):
        color = colors.get(str(row.meta_loss), "#4a5568")
        is_full = (
            bool(row.P)
            and bool(row.L)
            and bool(row.H)
            and str(row.meta_loss) == "clipped_squared"
        )
        is_best = row.cell == best["cell"]
        marker = "*" if is_full else ("D" if is_best else "o")
        size = 240 if is_full else (120 if is_best else 70)
        edge = "white"
        axis_ace.scatter(
            float(row.ace) * 100.0,
            y,
            marker=marker,
            s=size,
            color=color,
            edgecolor=edge,
            linewidth=0.8,
            zorder=4,
        )
        axis_bound.scatter(
            float(row.bound),
            y,
            marker=marker,
            s=size,
            color=color,
            edgecolor=edge,
            linewidth=0.8,
            zorder=4,
        )
        label = _config_label(pd.Series(row._asdict()))
        if is_full:
            label += "  (full)"
        elif is_best:
            label += "  (best)"
        labels.append(label)
        axis_ace.text(
            float(row.ace) * 100.0 + 0.5,
            y,
            _vn_number(float(row.ace) * 100.0, 1),
            va="center",
            fontsize=7,
            color="#4a5568",
        )
        axis_bound.text(
            float(row.bound) + 0.025,
            y,
            _vn_number(float(row.bound), 2),
            va="center",
            fontsize=7,
            color="#4a5568",
        )

    baseline = cells[
        (~cells["P"]) & (~cells["L"]) & (~cells["H"])
        & (cells["meta_loss"] == "squared")
    ]
    if not baseline.empty:
        base_row = baseline.iloc[0]
        axis_ace.scatter(
            float(base_row["ace"]) * 100.0,
            -1.0,
            marker="s",
            s=80,
            color="#c53030",
            edgecolor="white",
            linewidth=0.8,
            zorder=4,
        )
        axis_ace.text(
            float(base_row["ace"]) * 100.0 + 0.5,
            -1.0,
            _vn_number(float(base_row["ace"]) * 100.0, 1),
            va="center",
            fontsize=7,
            color="#c53030",
        )
        axis_bound.text(
            1.355,
            -1.0,
            f"{_vn_number(float(base_row['bound']), 0)}\n(ngoài trục)",
            ha="right",
            va="center",
            fontsize=7,
            color="#c53030",
        )
        labels.append("baseline (paper)")

    axis_ace.set_yticks(list(y_positions) + ([-1.0] if not baseline.empty else []))
    axis_ace.set_yticklabels(labels, fontsize=8)
    for axis in (axis_ace, axis_bound):
        axis.axhline(-0.5, color="#cbd5e0", linewidth=1.0, linestyle="--")
        axis.grid(axis="x", alpha=0.25)
        axis.set_ylim(-1.9, len(rows) - 0.1)
        axis.invert_yaxis()

    axis_ace.set_xlim(20.0, 40.0)
    axis_ace.set_xticks([20, 25, 30, 35])
    axis_ace.xaxis.set_major_formatter(_vn_ticks(0))
    axis_ace.set_xlabel("ACE (%)")
    axis_ace.set_title("Sai số thật")
    axis_bound.set_xlim(0.84, 1.36)
    axis_bound.set_xticks([0.9, 1.0, 1.1, 1.2, 1.3])
    axis_bound.xaxis.set_major_formatter(_vn_ticks(1))
    axis_bound.set_xlabel("bound / mẫu (thấp hơn = chặt hơn)")
    axis_bound.set_title("Độ chặt của bound")

    handles = [
        plt.Line2D([], [], marker="o", linestyle="", color=colors[key], label=label)
        for key, label in (
            ("squared", "squared"),
            ("clipped_squared", "clipped"),
            ("hinge", "hinge"),
        )
    ]
    fig.legend(
        handles,
        [handle.get_label() for handle in handles],
        loc="lower center",
        ncol=3,
        frameon=False,
        fontsize=8,
        bbox_to_anchor=(0.5, -0.01),
    )
    fig.suptitle(
        f"Trade-off ACE–bound cho {len(rows)} cấu hình coverage 100%", y=1.02
    )
    fig.subplots_adjust(left=0.28, right=0.98, bottom=0.17, wspace=0.08)
    paths.append(_save_figure("e10_tradeoff.png"))
    return paths


def figure_e10_rsweep(rsweep: pd.DataFrame) -> list[Path]:
    """Two-panel R sweep: ACE is flat while the bound loosens."""
    paths: list[Path] = []
    if rsweep.empty:
        return paths
    sweep = (
        rsweep[rsweep["dataset"] == "syn1"]
        .groupby("extra_R", as_index=False)
        .agg(ace=("ace_mean", "mean"), bound=("bound_per_sample", "mean"))
        .sort_values("extra_R")
    )
    if sweep.empty:
        return paths
    x = np.arange(len(sweep), dtype=float)
    fig, (axis_ace, axis_bound) = plt.subplots(
        2, 1, sharex=True, figsize=(7.4, 5.4)
    )
    axis_ace.plot(
        x,
        sweep["ace"] * 100.0,
        color="#2b6cb0",
        marker="o",
        linewidth=1.5,
        markersize=6,
    )
    axis_ace.scatter(
        x[0],
        float(sweep.iloc[0]["ace"]) * 100.0,
        marker="*",
        s=180,
        color="#1a365d",
        zorder=5,
    )
    for xi, value in zip(x, sweep["ace"] * 100.0):
        axis_ace.text(
            xi,
            value + 0.12,
            _vn_number(value, 1),
            ha="center",
            fontsize=7,
            color="#2b6cb0",
        )
    axis_ace.set_ylim(35.5, 38.3)
    axis_ace.yaxis.set_major_formatter(_vn_ticks(1))
    axis_ace.set_ylabel("ACE (%)")
    axis_ace.set_title("ACE gần như không đổi (Δ < 0,25 điểm)")
    axis_ace.grid(alpha=0.25)

    axis_bound.plot(
        x,
        sweep["bound"],
        color="#c53030",
        marker="o",
        linewidth=1.5,
        markersize=6,
    )
    axis_bound.scatter(
        x[0],
        float(sweep.iloc[0]["bound"]),
        marker="*",
        s=180,
        color="#1a365d",
        zorder=5,
    )
    for xi, value in zip(x, sweep["bound"]):
        axis_bound.text(
            xi,
            value + 0.35,
            _vn_number(value, 2),
            ha="center",
            fontsize=7,
            color="#c53030",
        )
    axis_bound.set_ylim(0.0, 14.8)
    axis_bound.yaxis.set_major_formatter(_vn_ticks(1))
    axis_bound.set_ylabel("bound / mẫu")
    axis_bound.set_title("Bound tăng ~15× (0,88 → 13,27)")
    axis_bound.grid(alpha=0.25)

    axis_bound.set_xticks(x)
    axis_bound.set_xticklabels([f"{value:g}" for value in sweep["extra_R"]])
    axis_bound.set_xlabel("R (projection radius)")
    fig.suptitle(
        "R sweep: tăng R chỉ làm bound lỏng hơn, không cải thiện ACE",
        y=1.02,
    )
    fig.subplots_adjust(bottom=0.12, hspace=0.35)
    paths.append(_save_figure("e10_rsweep.png"))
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
        axis.yaxis.set_major_formatter(_vn_ticks(1))
        axis.grid(alpha=0.25)
        twin = axis.twinx()
        twin.plot(part["extra_R"], part["bound"], marker="s", color="#c53030", label="bound / m")
        twin.set_ylabel("theorem bound per sample", color="#c53030")
        twin.set_yscale("log")
        twin.yaxis.set_major_formatter(_vn_log_ticks())
        axis.set_title(dataset)
    fig.suptitle("Theorem-faithful schedule: accuracy and bound cannot be improved together", y=1.02)
    paths.append(_save_figure("e10_radius.png"))
    return paths


def _ablation_from_factorial(frame: pd.DataFrame) -> pd.DataFrame:
    """Derive the six ablation variants from the corrected factorial cells."""
    cells = _factorial_cells(frame)
    mapping = [
        ("A. Section6 · squared", "P0-L0-H0-Bsquared", "Section6"),
        ("B. Section6 · clipped", "P0-L0-H0-Bclipped_squared", "Section6"),
        ("F. Section6 · hinge", "P0-L0-H0-Bhinge", "Section6"),
        ("C. Theorem · squared", "P1-L1-H1-Bsquared", "Theorem"),
        ("D. Theorem · clipped", "P1-L1-H1-Bclipped_squared", "Theorem"),
        ("E. Theorem · hinge", "P1-L1-H1-Bhinge", "Theorem"),
    ]
    records: list[dict[str, Any]] = []
    for order, (label, cell, group) in enumerate(mapping):
        match = cells[cells["cell"] == cell]
        if match.empty:
            continue
        row = match.iloc[0]
        records.append(
            {
                "order": order,
                "label": label,
                "group": group,
                "ace": float(row["ace"]),
                "bound": float(row["bound"]),
                "coverage": float(row["coverage"]),
                "meta_loss": str(row["meta_loss"]),
            }
        )
    return pd.DataFrame(records)


def figure_e10_ablation(factorial: pd.DataFrame) -> list[Path]:
    """Plot the six ablation variants derived from the factorial cells."""
    paths: list[Path] = []
    if factorial.empty:
        return paths
    table = _ablation_from_factorial(factorial)
    if table.empty:
        return paths
    table = table.sort_values("order", ascending=False)
    colors = {
        "squared": "#2b6cb0",
        "clipped_squared": "#dd6b20",
        "hinge": "#2f855a",
    }
    fig, axis = plt.subplots(figsize=(8.2, 4.0))
    y = np.arange(len(table), dtype=float)
    axis.barh(
        y,
        table["ace"] * 100.0,
        color=[colors.get(str(value), "#4a5568") for value in table["meta_loss"]],
    )
    axis.set_yticks(y)
    axis.set_yticklabels(table["label"], fontsize=8.5)
    axis.xaxis.set_major_formatter(_vn_ticks(0))
    axis.set_xlabel("ACE (%)")
    axis.set_title("Ablation A–F trên syn1 (10 seeds)")
    axis.grid(axis="x", alpha=0.25)
    for yi, value in zip(y, table["ace"] * 100.0):
        axis.text(value + 0.4, yi, _vn_number(value, 1), va="center", fontsize=8)
    paths.append(_save_figure("e10_ablation.png"))
    return paths


def figure_e10_attribution(factorial: pd.DataFrame) -> list[Path]:
    """Combine Shapley attribution with the derived absolute ablation."""
    paths: list[Path] = []
    if factorial.empty:
        return paths
    shapley_table, baseline, full = _shapley_table(factorial)
    ablation = _ablation_from_factorial(factorial)
    if shapley_table.empty or ablation.empty:
        return paths
    fig, (axis_shapley, axis_ablation) = plt.subplots(
        1, 2, figsize=(11.6, 4.4), gridspec_kw={"width_ratios": [1.0, 1.1]}
    )

    factor_labels = {
        "P": "Chiếu R",
        "L": "λ",
        "H": "Lịch η",
        "B": "Loss bị chặn",
    }
    factors = ["P", "L", "H", "B"]
    means = [shapley_table[factor].mean() for factor in factors]
    errors = [shapley_table[factor].std(ddof=1) for factor in factors]
    x = np.arange(len(factors))
    axis_shapley.bar(
        x,
        means,
        yerr=errors,
        capsize=4,
        color=["#2b6cb0", "#805ad5", "#dd6b20", "#38a169"],
    )
    axis_shapley.axhline(0.0, color="black", linewidth=0.8)
    axis_shapley.set_xticks(x)
    axis_shapley.set_xticklabels([factor_labels[factor] for factor in factors])
    axis_shapley.set_ylabel("Đóng góp vào ACE (điểm %)")
    axis_shapley.yaxis.set_major_formatter(_vn_ticks(0))
    axis_shapley.set_title("Shapley: giả thiết nào đóng góp bao nhiêu")
    axis_shapley.grid(axis="y", alpha=0.25)
    for index, value in enumerate(means):
        axis_shapley.text(
            index + 0.43,
            value,
            _vn_signed(value, 1),
            ha="left",
            va="center",
            fontsize=8,
        )
    axis_shapley.set_xlim(-0.55, 3.95)
    axis_shapley.text(
        0.02,
        0.05,
        f"A→D: {_vn_number(baseline, 1)}% → {_vn_number(full, 1)}% "
        f"({_vn_signed(full - baseline, 1)})",
        transform=axis_shapley.transAxes,
        va="bottom",
        fontsize=8,
    )

    ablation = ablation.sort_values("order", ascending=False)
    y = np.arange(len(ablation), dtype=float)
    colors = {
        "squared": "#2b6cb0",
        "clipped_squared": "#dd6b20",
        "hinge": "#2f855a",
    }
    axis_ablation.barh(
        y,
        ablation["ace"] * 100.0,
        color=[colors.get(str(value), "#4a5568") for value in ablation["meta_loss"]],
    )
    axis_ablation.set_yticks(y)
    axis_ablation.set_yticklabels(ablation["label"], fontsize=8)
    axis_ablation.xaxis.set_major_formatter(_vn_ticks(0))
    axis_ablation.set_xlabel("ACE (%)")
    axis_ablation.set_title("Ablation: ACE tuyệt đối A–F (F ngoài Shapley)")
    axis_ablation.grid(axis="x", alpha=0.25)
    for yi, value in zip(y, ablation["ace"] * 100.0):
        axis_ablation.text(value + 0.4, yi, _vn_number(value, 1), va="center", fontsize=7.5)
    for yi, row in zip(y, ablation.itertuples()):
        if row.label.startswith("F."):
            axis_ablation.text(
                0.98,
                yi,
                "Section6-hinge",
                transform=axis_ablation.get_yaxis_transform(),
                ha="right",
                va="center",
                fontsize=7,
                color="#2f855a",
            )
        if row.label.startswith("D."):
            axis_ablation.text(
                0.98,
                yi,
                "full theorem",
                transform=axis_ablation.get_yaxis_transform(),
                ha="right",
                va="center",
                fontsize=7,
                color="#dd6b20",
            )

    fig.suptitle(
        "Từ đóng góp từng giả thiết đến ACE tuyệt đối (syn1, 10 seeds)",
        y=1.02,
    )
    fig.subplots_adjust(left=0.28, right=0.98, bottom=0.16, wspace=0.55)
    paths.append(_save_figure("e10_attribution.png"))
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
        axis.xaxis.set_major_formatter(_vn_log_ticks())
        axis.yaxis.set_major_formatter(_vn_ticks(0))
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
        axis.xaxis.set_major_formatter(_vn_log_ticks())
        axis.yaxis.set_major_formatter(_vn_ticks(3))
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
    e9c = load_experiment("e9_confidence")
    e10h = load_experiment("e10_horizon")
    e10t = load_experiment("e10_theorem")
    e10f = load_experiment("e10_factorial")
    e10r = load_experiment("e10_rsweep")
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
    figure_e9_scale_syn1(e9)
    figure_e9_scatter(e9)
    figure_e9_confidence(e9c)
    figure_e9_anatomy(e9)
    figure_e10_shapley(e10f)
    figure_e10_tradeoff(e10f)
    figure_e10_rsweep(e10r)
    figure_e10_radius(e10t)
    figure_e10_ablation(e10f)
    figure_e10_attribution(e10f)
    figure_e11_cover(e11)
    figure_e11_time(e11t)

    lines: list[str] = []
    lines.append("# Stage-2 critique: numerical appendix\n")
    lines.append(
        "Each experiment family is tracked by one W&B run; the run ids, local "
        "directories and URLs are in `wandb_runs.json`.  The eight aggregate runs "
        "were synced to W&B; the per-configuration JSON records under "
        "`results/critique/` are the primary record.\n"
    )

    lines.append("## E9 — theorem surrogate versus deployed error\n")
    lines.append(
        "`ACE` is the paper's metric (0/1 for classification, absolute for "
        "regression).  `deployed` is the current loss of the mixed prediction; "
        "`committee` is the Jensen-weighted loss of the two components; "
        "`surrogate` is the theorem's `CE_t / m_t`, i.e. the per-sample mean "
        "of `alpha * e_meta + (1-alpha) * l_current`; "
        "`bound/m` is the proof reading of Theorem 1 per observation "
        "(`bound_t / m_t`).  "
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

    if not e9c.empty:
        bins = _confidence_frame(e9c)
        if not bins.empty:
            lines.append("### E9 confidence bins\n")
            lines.append(
                "Mỗi dòng so sánh decile tự tin thấp nhất (bin 0), ACE thấp "
                "nhất trong 10 decile, và decile cao nhất (bin 9).  `ACE` là "
                "sai số thật; `CE` là loss của định lý.\n"
            )
            records = []
            grouped_bins = (
                bins.groupby(["dataset", "meta_loss", "bin"], as_index=False)
                .agg(mean_ace=("mean_ace", "mean"), mean_ce=("mean_ce", "mean"))
            )
            for (dataset, meta_loss), part in grouped_bins.groupby(
                ["dataset", "meta_loss"]
            ):
                part = part.sort_values("bin")
                low = part.iloc[0]
                high = part.iloc[-1]
                records.append(
                    {
                        "dataset": dataset,
                        "meta_loss": meta_loss,
                        "ACE low": f"{low['mean_ace'] * 100:.2f}%",
                        "ACE min": f"{part['mean_ace'].min() * 100:.2f}%",
                        "ACE high": f"{high['mean_ace'] * 100:.2f}%",
                        "CE low": f"{low['mean_ce']:.2f}",
                        "CE high": f"{high['mean_ce']:.2f}",
                    }
                )
            lines.append(pd.DataFrame(records).to_markdown(index=False) + "\n")

    if not e9.empty:
        anatomy = _anatomy_frame(e9)
        anatomy = anatomy[anatomy["dataset"].isin(["syn1", "syn2"])]
        if not anatomy.empty:
            lines.append("### E9 bound anatomy\n")
            total = anatomy["expert"] + anatomy["current"] + anatomy["regret"]
            table = pd.DataFrame(
                {
                    "dataset": anatomy["dataset"],
                    "meta_loss": anatomy["meta_loss"],
                    "expert share": (anatomy["expert"] / total).map(
                        lambda value: f"{value * 100:.2f}%"
                    ),
                    "current share": (anatomy["current"] / total).map(
                        lambda value: f"{value * 100:.3f}%"
                    ),
                    "regret share": (anatomy["regret"] / total).map(
                        lambda value: f"{value * 100:.2f}%"
                    ),
                    "bound/m": (anatomy["bound"] / anatomy["m"]).map(
                        lambda value: f"{value:.2f}"
                    ),
                    "ACE": anatomy["ace"].map(lambda value: f"{value * 100:.2f}%"),
                }
            )
            lines.append(table.to_markdown(index=False) + "\n")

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
    if not e10f.empty:
        ablation = _ablation_from_factorial(e10f)
        if not ablation.empty:
            lines.append("### Ablation A–F (derived from factorial, 10 seeds)\n")
            theorem = ablation["group"] == "Theorem"
            table = pd.DataFrame(
                {
                    "Biến thể": ablation["label"],
                    "ACE": ablation["ace"].map(lambda value: f"{value * 100:.2f}%"),
                    "bound/m": [
                        f"{value:.2f}" if valid else "—"
                        for value, valid in zip(ablation["bound"], theorem)
                    ],
                    "coverage": [
                        f"{value:.2f}" if valid else "—"
                        for value, valid in zip(ablation["coverage"], theorem)
                    ],
                }
            )
            lines.append(table.to_markdown(index=False) + "\n")
            lines.append(
                "A–F được suy trực tiếp từ các ô factorial đã sửa $m_t=100$; "
                "F là Section6-hinge, không nằm trong tổng Shapley. Bound/coverage "
                "chỉ áp dụng cho C–E; A/B/F không chiếu nên bound tại $R=1$ không "
                "có hiệu lực.\n"
            )

    if not e10f.empty:
        lines.append("### E10 factorial — Shapley (syn1)\n")
        shapley_table, baseline, full = _shapley_table(e10f)
        if not shapley_table.empty:
            factor_labels = {
                "P": "Chiếu R",
                "L": "λ",
                "H": "Lịch η",
                "B": "Loss bị chặn",
            }
            records = []
            for factor, label in factor_labels.items():
                records.append(
                    {
                        "Yếu tố": label,
                        "Shapley (điểm ACE)": f"{shapley_table[factor].mean():+.2f}",
                        "Độ lệch chuẩn": f"{shapley_table[factor].std(ddof=1):.2f}",
                    }
                )
            lines.append(pd.DataFrame(records).to_markdown(index=False) + "\n")
            lines.append(
                f"Baseline = {baseline:.2f}% ACE; full theorem = {full:.2f}% ACE; "
                f"tổng Shapley = {full - baseline:+.2f} điểm.\n"
            )

        cells = _factorial_cells(e10f)
        if not cells.empty:
            lines.append("### E10 factorial — Trade-off candidates\n")
            valid = cells[cells["coverage"] >= 0.999]
            candidates = []
            baseline_row = cells[
                (~cells["P"]) & (~cells["L"]) & (~cells["H"])
                & (cells["meta_loss"] == "squared")
            ]
            full_row = cells[
                (cells["P"]) & (cells["L"]) & (cells["H"])
                & (cells["meta_loss"] == "clipped_squared")
            ]
            for frame, label in (
                (baseline_row, "baseline"),
                (full_row, "full theorem"),
            ):
                if not frame.empty:
                    row = frame.iloc[0]
                    candidates.append(
                        {
                            "Cấu hình": label,
                            "ACE": f"{row['ace'] * 100:.2f}%",
                            "bound/m": f"{row['bound']:.2f}",
                            "coverage": f"{row['coverage']:.2f}",
                        }
                    )
            if not valid.empty:
                best_ace = valid.loc[valid["ace"].idxmin()]
                tightest = valid.loc[valid["bound"].idxmin()]
                for row, label in (
                    (best_ace, "ACE thấp nhất (coverage 100%)"),
                    (tightest, "bound chặt nhất (coverage 100%)"),
                ):
                    candidates.append(
                        {
                            "Cấu hình": label,
                            "ACE": f"{row['ace'] * 100:.2f}%",
                            "bound/m": f"{row['bound']:.2f}",
                            "coverage": f"{row['coverage']:.2f}",
                        }
                    )
            lines.append(pd.DataFrame(candidates).to_markdown(index=False) + "\n")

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
        ("e9_confidence", e9c),
        ("e10_horizon", e10h),
        ("e10_theorem", e10t),
        ("e10_factorial", e10f),
        ("e10_rsweep", e10r),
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
