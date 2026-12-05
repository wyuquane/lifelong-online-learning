"""Stage-2 diagnostics: compare the theorem's surrogate with the deployed error.

The paper's Theorem 1 bounds the weighted committee loss

    CE_t = sum_i alpha_i * e_{t,i}(k_t) + (1 - alpha_i) * l_{t,i}(f_t),

where ``e`` is the meta loss (squared in Section 6) and ``l`` is the current
predictor loss (hinge or absolute).  The experiments, however, report the
zero-one (classification) or absolute (regression) error of the *mixed*
prediction ``alpha_i * k_t + (1 - alpha_i) * f_t``.  This module measures every
step of that gap on the same per-sample trace:

    theorem surrogate  ->  Jensen committee loss  ->  deployed loss  ->  ACE

It also records the violations of the theorem's hypotheses (unbounded meta
loss, post-hoc ``R``, constant learning rate, known task length) and the
cover-set diagnostics used by the AKLOMS critique.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from .theory import TaskTrace, greedy_packing, loss_values


@dataclass
class TaskDecomposition:
    """Per-task quantities in the surrogate-to-ACE decomposition."""

    task_index: int
    task_id: str
    t: int
    m: int
    ace: float
    deployed_loss: float
    component_loss: float
    surrogate: float
    meta_loss_mean: float
    meta_loss_max: float
    meta_loss_fraction_above_one: float
    beta_e2_over_e: float
    meta_regret: float
    expert_loss: float
    current_oracle_loss: float
    regret_bound: float
    expert_term: float | None
    current_term: float | None
    regret_expert: float | None
    regret_current: float | None
    epsilon_mean: float
    alpha_mean: float
    weight_norm_max: float
    cover_size_final: int
    knowledge_size: int
    restarts_final: int
    cover_seconds: float
    meta_predict_seconds: float
    bound_proof: float | None = None
    bound_display: float | None = None
    ce: float | None = None


def _mean(values: np.ndarray) -> float:
    """Return the finite mean of an array, or ``nan`` when empty."""
    finite = np.asarray(values, dtype=np.float64)
    finite = finite[np.isfinite(finite)]
    return float(np.mean(finite)) if finite.size else float("nan")


def decompose_task(
    trace: TaskTrace,
    task_type: str,
    meta_loss: str,
    current_loss: str,
) -> TaskDecomposition:
    """Compute the surrogate, committee, deployed and ACE losses for one task.

    Parameters
    ----------
    trace : TaskTrace
        Instrumented task produced by :func:`aklo.theory.trace_stream`.
    task_type : str
        ``"classification"`` or ``"regression"``.
    meta_loss : str
        Loss used by the meta-hypothesis (``"squared"``, ``"hinge"`` or
        ``"clipped_squared"``).
    current_loss : str
        Loss used by the current predictor (``"hinge"`` or ``"absolute"``).

    Returns
    -------
    TaskDecomposition
        Per-task means and structural diagnostics.
    """
    y = np.asarray(trace.y, dtype=np.float64)
    alpha = np.asarray(trace.alpha, dtype=np.float64)
    current = np.asarray(trace.current_pred, dtype=np.float64)
    meta = np.asarray(trace.meta_pred, dtype=np.float64)
    final = np.asarray(trace.final_pred, dtype=np.float64)

    current_values = loss_values(y, current, current_loss)
    meta_values = loss_values(y, meta, meta_loss)
    final_values = loss_values(y, final, current_loss)
    component_values = alpha * loss_values(y, meta, current_loss) + (
        1.0 - alpha
    ) * current_values
    surrogate_values = alpha * meta_values + (1.0 - alpha) * current_values
    if task_type == "classification":
        ace_values = loss_values(y, final, "zero_one")
    else:
        ace_values = np.abs(final - y)

    expert_loss = float("nan")
    meta_regret = float("nan")
    if trace.member_loss.size:
        weighted = (alpha[:, None] * trace.member_loss).sum(axis=0)
        best = int(np.argmin(weighted))
        expert_loss = float(weighted[best])
        meta_regret = float((alpha * meta_values).sum() - expert_loss)

    beta_e2_over_e = float("nan")
    if trace.beta.size and trace.beta.shape[1] == trace.member_loss.shape[1]:
        denominator = np.sum(trace.beta * trace.member_loss, axis=1)
        numerator = np.sum(trace.beta * trace.member_loss**2, axis=1)
        mask = denominator > 0.0
        if np.any(mask):
            beta_e2_over_e = float(
                np.mean(numerator[mask] / denominator[mask])
            )

    alpha_sum = float(np.sum(alpha))
    task_number = trace.task_index + 1
    regret_bound = (
        math.sqrt(2.0 * math.log(max(1, task_number - 1)) * alpha_sum)
        if alpha_sum > 0.0
        else 0.0
    )

    return TaskDecomposition(
        task_index=trace.task_index,
        task_id=trace.task_id,
        t=trace.task_index + 1,
        m=trace.n_samples,
        ace=_mean(ace_values),
        deployed_loss=_mean(final_values),
        component_loss=_mean(component_values),
        surrogate=_mean(surrogate_values),
        meta_loss_mean=_mean(meta_values),
        meta_loss_max=float(np.max(meta_values)) if meta_values.size else float("nan"),
        meta_loss_fraction_above_one=float(np.mean(meta_values > 1.0))
        if meta_values.size
        else float("nan"),
        beta_e2_over_e=beta_e2_over_e,
        meta_regret=meta_regret,
        expert_loss=expert_loss,
        current_oracle_loss=float("nan"),
        regret_bound=regret_bound,
        expert_term=None,
        current_term=None,
        regret_expert=None,
        regret_current=None,
        epsilon_mean=_mean(trace.epsilon),
        alpha_mean=_mean(alpha),
        weight_norm_max=float(np.max(trace.weight_norm))
        if trace.weight_norm.size
        else float("nan"),
        cover_size_final=int(trace.cover_size[-1]) if trace.cover_size.size else 0,
        knowledge_size=int(trace.knowledge_size),
        restarts_final=int(trace.restarts[-1]) if trace.restarts.size else 0,
        cover_seconds=float(trace.cover_seconds[-1])
        if trace.cover_seconds.size
        else 0.0,
        meta_predict_seconds=float(trace.meta_predict_seconds[-1])
        if trace.meta_predict_seconds.size
        else 0.0,
    )


def attach_bounds(
    tasks: list[TaskDecomposition],
    analysis: dict[str, Any],
) -> list[TaskDecomposition]:
    """Copy the Theorem 1 quantities from :func:`analyze_trace` into tasks.

    The theory analysis and the decomposition use the same task order, so the
    two lists are aligned by position.  Missing entries are left as ``None``.
    """
    entries = analysis.get("tasks", [])
    for task, entry in zip(tasks, entries):
        task.bound_proof = entry.get("bound_proof")
        task.bound_display = entry.get("bound_display")
        task.ce = entry.get("CE")
        task.current_oracle_loss = entry.get("current")
        task.expert_term = entry.get("expert")
        task.current_term = entry.get("current")
        task.regret_expert = entry.get("regret_expert")
        task.regret_current = entry.get("regret_current")
    return tasks


def _auc(scores: np.ndarray, labels: np.ndarray) -> float:
    """Return the ROC AUC of ``scores`` as a detector of binary ``labels``."""
    scores = np.asarray(scores, dtype=np.float64)
    labels = np.asarray(labels, dtype=np.float64).astype(bool)
    if labels.size == 0 or labels.all() or (~labels).all():
        return float("nan")
    order = np.argsort(scores, kind="mergesort")
    ranks = np.empty(scores.size, dtype=np.float64)
    ranks[order] = np.arange(1, scores.size + 1, dtype=np.float64)
    # Average ranks for ties.
    sorted_scores = scores[order]
    start = 0
    for index in range(1, scores.size + 1):
        if index == scores.size or sorted_scores[index] != sorted_scores[start]:
            if index - start > 1:
                ranks[order[start:index]] = np.mean(
                    np.arange(start + 1, index + 1, dtype=np.float64)
                )
            start = index
    positives = int(labels.sum())
    negatives = int(labels.size - positives)
    rank_sum = float(ranks[labels].sum())
    return (rank_sum - positives * (positives + 1) / 2.0) / (
        positives * negatives
    )


def confidence_bins(
    traces: list[TaskTrace],
    task_type: str,
    meta_loss: str,
    current_loss: str,
    n_bins: int = 10,
) -> list[dict[str, float]]:
    """Bin samples by the absolute meta prediction and average ACE and CE.

    The theorem's meta loss is a function of the meta prediction ``k_t``.  A
    high ``|k_t|`` is "confidence": the squared loss rewards small predictions
    even when the sign is right.  This function ranks all samples of a run by
    ``|k_t|``, splits them into equal-count bins, and reports the mean
    confidence, ACE and theorem surrogate in each bin.

    Parameters
    ----------
    traces : list[TaskTrace]
        Instrumented tasks from :func:`aklo.theory.trace_stream`.
    task_type : str
        ``"classification"`` or ``"regression"``.
    meta_loss : str
        Loss used by the meta-hypothesis.
    current_loss : str
        Loss used by the current predictor.
    n_bins : int, optional
        Number of equal-count bins.

    Returns
    -------
    list[dict[str, float]]
        One record per bin with ``bin``, ``mean_abs_meta``, ``mean_ace``,
        ``mean_ce`` and ``count``.
    """
    abs_meta: list[np.ndarray] = []
    ace_values: list[np.ndarray] = []
    ce_values: list[np.ndarray] = []
    for trace in traces:
        if trace.n_members == 0:
            continue
        y = np.asarray(trace.y, dtype=np.float64)
        alpha = np.asarray(trace.alpha, dtype=np.float64)
        current_values = loss_values(y, trace.current_pred, current_loss)
        meta_values = loss_values(y, trace.meta_pred, meta_loss)
        ce = alpha * meta_values + (1.0 - alpha) * current_values
        if task_type == "classification":
            ace = loss_values(y, trace.final_pred, "zero_one")
        else:
            ace = np.abs(np.asarray(trace.final_pred) - y)
        abs_meta.append(np.abs(np.asarray(trace.meta_pred)))
        ace_values.append(ace)
        ce_values.append(ce)

    if not abs_meta:
        return []
    confidence = np.concatenate(abs_meta)
    ace_all = np.concatenate(ace_values)
    ce_all = np.concatenate(ce_values)
    order = np.argsort(confidence, kind="mergesort")
    n_bins = max(1, min(int(n_bins), len(order)))
    records: list[dict[str, float]] = []
    for index, chunk in enumerate(np.array_split(order, n_bins)):
        records.append(
            {
                "bin": float(index),
                "mean_abs_meta": float(np.mean(confidence[chunk])),
                "mean_ace": float(np.mean(ace_all[chunk])),
                "mean_ce": float(np.mean(ce_all[chunk])),
                "count": float(len(chunk)),
            }
        )
    return records


def shapley_values(
    values: dict[tuple[int, ...], float],
    n_factors: int,
) -> list[float]:
    """Return exact Shapley values for a binary factorial game.

    Parameters
    ----------
    values : dict[tuple[int, ...], float]
        Value of every coalition, keyed by a tuple of 0/1 bits of length
        ``n_factors``.  All ``2 ** n_factors`` coalitions must be present.
    n_factors : int
        Number of binary factors.

    Returns
    -------
    list[float]
        Shapley value of each factor, in factor order.
    """
    n_total = 2 ** int(n_factors)
    if len(values) != n_total:
        raise ValueError(
            f"Expected {n_total} coalition values, got {len(values)}"
        )
    factorial = [math.factorial(i) for i in range(n_factors + 1)]
    result: list[float] = []
    for factor in range(n_factors):
        others = [index for index in range(n_factors) if index != factor]
        phi = 0.0
        for size in range(n_factors):
            weight = factorial[size] * factorial[n_factors - size - 1] / factorial[n_factors]
            for subset in itertools.combinations(others, size):
                chosen = set(subset)
                with_key = tuple(
                    1 if (index == factor or index in chosen) else 0
                    for index in range(n_factors)
                )
                without_key = tuple(
                    1 if index in chosen else 0 for index in range(n_factors)
                )
                phi += weight * (values[with_key] - values[without_key])
        result.append(float(phi))
    return result


def summarize_decomposition(
    traces: list[TaskTrace],
    task_type: str,
    meta_loss: str,
    current_loss: str,
    analysis: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Aggregate the per-task decomposition and hypothesis violations.

    Parameters
    ----------
    traces : list[TaskTrace]
        Instrumented tasks.
    task_type : str
        ``"classification"`` or ``"regression"``.
    meta_loss : str
        Meta loss name used in the trace.
    current_loss : str
        Current-predictor loss name used in the trace.
    analysis : dict[str, Any] | None, optional
        Output of :func:`analyze_trace` for the same traces.

    Returns
    -------
    dict[str, Any]
        Task-level records plus task-averaged ratios and violation counters.
    """
    tasks = [
        decompose_task(trace, task_type, meta_loss, current_loss)
        for trace in traces
    ]
    if analysis is not None:
        tasks = attach_bounds(tasks, analysis)

    records = [asdict(task) for task in tasks]
    ace = np.array([task.ace for task in tasks], dtype=np.float64)
    deployed = np.array([task.deployed_loss for task in tasks], dtype=np.float64)
    component = np.array([task.component_loss for task in tasks], dtype=np.float64)
    surrogate = np.array([task.surrogate for task in tasks], dtype=np.float64)

    surrogate_samples: list[np.ndarray] = []
    deployed_samples: list[np.ndarray] = []
    ace_samples: list[np.ndarray] = []
    component_samples: list[np.ndarray] = []
    for trace in traces:
        y = np.asarray(trace.y, dtype=np.float64)
        alpha = np.asarray(trace.alpha, dtype=np.float64)
        current_values = loss_values(y, trace.current_pred, current_loss)
        meta_values = loss_values(y, trace.meta_pred, meta_loss)
        final_values = loss_values(y, trace.final_pred, current_loss)
        surrogate_samples.append(alpha * meta_values + (1.0 - alpha) * current_values)
        component_samples.append(
            alpha * loss_values(y, trace.meta_pred, current_loss)
            + (1.0 - alpha) * current_values
        )
        deployed_samples.append(final_values)
        if task_type == "classification":
            ace_samples.append(loss_values(y, trace.final_pred, "zero_one"))
        else:
            ace_samples.append(np.abs(trace.final_pred - y))

    surrogate_all = np.concatenate(surrogate_samples)
    component_all = np.concatenate(component_samples)
    deployed_all = np.concatenate(deployed_samples)
    ace_all = np.concatenate(ace_samples)
    error_label = ace_all > 0.0 if task_type == "classification" else ace_all > np.median(ace_all)

    metas = np.array([task.meta_loss_mean for task in tasks], dtype=np.float64)
    bounds = np.array(
        [task.bound_proof if task.bound_proof is not None else np.nan for task in tasks],
        dtype=np.float64,
    )
    trivial = 1.0 if task_type == "classification" else float(np.mean(np.abs(
        np.concatenate([np.asarray(trace.y, dtype=np.float64) for trace in traces])
    )))

    summary = {
        "task_type": task_type,
        "meta_loss": meta_loss,
        "current_loss": current_loss,
        "n_tasks": len(tasks),
        "n_samples": int(sum(trace.n_samples for trace in traces)),
        "ace_mean": _mean(ace),
        "deployed_loss_mean": _mean(deployed),
        "component_loss_mean": _mean(component),
        "surrogate_mean": _mean(surrogate),
        "meta_loss_mean": _mean(metas),
        "meta_loss_max": float(
            max(task.meta_loss_max for task in tasks)
        ),
        "meta_loss_fraction_above_one": _mean(
            np.array([task.meta_loss_fraction_above_one for task in tasks])
        ),
        "beta_e2_over_e_mean": _mean(
            np.array([task.beta_e2_over_e for task in tasks])
        ),
        "meta_regret_mean": _mean(
            np.array([task.meta_regret for task in tasks])
        ),
        "regret_bound_mean": _mean(
            np.array([task.regret_bound for task in tasks])
        ),
        "meta_regret_over_bound": _mean(
            np.array([task.meta_regret for task in tasks])
        )
        / max(_mean(np.array([task.regret_bound for task in tasks])), 1e-12),
        "expert_loss_mean": _mean(
            np.array([task.expert_loss for task in tasks])
        ),
        "current_oracle_mean": _mean(
            np.array([task.current_oracle_loss for task in tasks])
        ),
        "oracle_sum_per_sample": (
            _mean(np.array([task.expert_loss for task in tasks]))
            + _mean(np.array([task.current_oracle_loss for task in tasks]))
        )
        / max(1, int(np.mean([task.m for task in tasks]))),
        "min_oracle_per_sample": min(
            _mean(np.array([task.expert_loss for task in tasks])),
            _mean(np.array([task.current_oracle_loss for task in tasks])),
        )
        / max(1, int(np.mean([task.m for task in tasks]))),
        "bound_mean": _mean(bounds),
        "bound_per_sample": _mean(bounds)
        / max(1, int(np.mean([task.m for task in tasks]))),
        "ce_per_sample": _mean(
            np.array([task.ce if task.ce is not None else np.nan for task in tasks])
        )
        / max(1, int(np.mean([task.m for task in tasks]))),
        "trivial_bound_per_sample": trivial,
        "surrogate_over_ace": _mean(surrogate) / max(_mean(ace), 1e-12),
        "deployed_over_ace": _mean(deployed) / max(_mean(ace), 1e-12),
        "bound_over_ace": (_mean(bounds) / max(1, int(np.mean([task.m for task in tasks]))))
        / max(_mean(ace), 1e-12),
        "bound_over_trivial": (_mean(bounds) / max(1, int(np.mean([task.m for task in tasks]))))
        / max(trivial, 1e-12),
        "surrogate_auc": _auc(surrogate_all, error_label),
        "component_auc": _auc(component_all, error_label),
        "deployed_auc": _auc(deployed_all, error_label),
        "mean_alpha": _mean(np.array([task.alpha_mean for task in tasks])),
        "mean_epsilon": _mean(np.array([task.epsilon_mean for task in tasks])),
        "max_weight_norm": float(
            max(task.weight_norm_max for task in tasks)
        ),
        "restarts_mean": _mean(np.array([task.restarts_final for task in tasks])),
        "cover_ratio_mean": _mean(
            np.array(
                [
                    task.cover_size_final / task.knowledge_size
                    if task.knowledge_size
                    else 0.0
                    for task in tasks
                ]
            )
        ),
        "cover_seconds_mean": _mean(
            np.array([task.cover_seconds for task in tasks])
        ),
        "meta_predict_seconds_mean": _mean(
            np.array([task.meta_predict_seconds for task in tasks])
        ),
        "confidence_bins": confidence_bins(
            traces, task_type, meta_loss, current_loss
        ),
        "tasks": records,
    }
    return summary


def cover_mismatch(trace: TaskTrace, tau: float) -> dict[str, float]:
    """Compare the prediction-space cover with the loss-space packing number.

    The algorithm adds a model when its raw prediction is at least ``2 * tau``
    from every model in the cover.  The theory defines the packing on the loss
    sequence.  This function reports both quantities and the fraction of model
    pairs that are prediction-close but loss-far.
    """
    if trace.member_pred.shape[1] < 2 or tau <= 0.0:
        return {
            "tau": float(tau),
            "prediction_cover": float(len(trace.cover_indices)),
            "loss_packing_tau": float("nan"),
            "loss_packing_2tau": float("nan"),
            "prediction_close_loss_far_fraction": float("nan"),
        }
    prediction_packing = len(greedy_packing(trace.member_pred, 2.0 * tau))
    loss_packing_tau = len(greedy_packing(trace.member_loss, tau))
    loss_packing_2tau = len(greedy_packing(trace.member_loss, 2.0 * tau))

    prediction_pairs = np.abs(
        trace.member_pred[:, :, None] - trace.member_pred[:, None, :]
    )
    loss_pairs = np.abs(
        trace.member_loss[:, :, None] - trace.member_loss[:, None, :]
    )
    upper = np.triu_indices(trace.member_pred.shape[1], k=1)
    pred_distance = prediction_pairs.max(axis=0)[upper]
    loss_distance = loss_pairs.max(axis=0)[upper]
    close = pred_distance < 2.0 * tau
    far = loss_distance >= 2.0 * tau
    fraction = float(np.mean(close & far)) if close.size else float("nan")
    return {
        "tau": float(tau),
        "prediction_cover": float(len(trace.cover_indices)),
        "prediction_packing_2tau": float(prediction_packing),
        "loss_packing_tau": float(loss_packing_tau),
        "loss_packing_2tau": float(loss_packing_2tau),
        "prediction_close_loss_far_fraction": fraction,
    }


def _format(value: Any, digits: int = 3) -> str:
    """Format a number for the Markdown report."""
    if value is None:
        return "–"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, float):
        if math.isnan(value):
            return "–"
        return f"{value:.{digits}f}"
    return str(value)


def render_markdown(summary: dict[str, Any], title: str) -> str:
    """Render one decomposition summary as a compact Markdown report."""
    lines = [f"# {title}", ""]
    lines.append(
        "| Quantity | Value |\n| --- | ---: |"
    )
    for key in (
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
        "meta_regret_over_bound",
        "oracle_sum_per_sample",
        "min_oracle_per_sample",
        "restarts_mean",
        "cover_ratio_mean",
    ):
        lines.append(f"| `{key}` | {_format(summary.get(key))} |")
    lines.append("")
    lines.append("## Per-task records")
    lines.append("")
    lines.append(
        "| Task | t | m | ACE | deployed | committee | surrogate | ε | α | cover | restarts |"
    )
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for task in summary.get("tasks", []):
        lines.append(
            "| {task_id} | {t} | {m} | {ace} | {deployed} | {committee} | {surrogate} | {eps} | {alpha} | {cover} | {restarts} |".format(
                task_id=task["task_id"],
                t=task["t"],
                m=task["m"],
                ace=_format(task["ace"]),
                deployed=_format(task["deployed_loss"]),
                committee=_format(task["component_loss"]),
                surrogate=_format(task["surrogate"]),
                eps=_format(task["epsilon_mean"]),
                alpha=_format(task["alpha_mean"]),
                cover=task["cover_size_final"],
                restarts=task["restarts_final"],
            )
        )
    return "\n".join(lines) + "\n"
