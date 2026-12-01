"""Tests for the stage-2 critique diagnostics and theorem options."""

from __future__ import annotations

import numpy as np

from aklo.critique import decompose_task, summarize_decomposition
from aklo.models.aklo import AKLO
from aklo.models.akloms import AKLOMS
from aklo.models.linear import LinearSnapshot, OnlineLinearModel
from aklo.theory import TaskTrace


def test_inverse_eta_and_projection() -> None:
    """The theorem schedule uses 1/(i lambda) and respects the norm ball."""
    model = OnlineLinearModel(
        2,
        loss="hinge",
        eta=1.0,
        lambda_=0.5,
        eta_schedule="inverse",
        project_radius=1.0,
    )
    assert model.effective_eta() == 2.0
    for _ in range(5):
        model.update(np.array([3.0, 4.0]), 1.0)
    assert model.norm() <= 1.0 + 1e-9


def test_constant_eta_does_not_project() -> None:
    """The default Section 6 update leaves the weight norm unbounded."""
    model = OnlineLinearModel(2, loss="hinge", eta=1.0, lambda_=0.0)
    for _ in range(5):
        model.update(np.array([3.0, 4.0]), 1.0)
    assert model.norm() > 1.0


def test_horizon_scale_changes_epsilon() -> None:
    """A larger assumed horizon lowers the meta learning rate."""
    snapshot = LinearSnapshot(u=np.ones(2), s=1.0)
    model = AKLO(
        2,
        "classification",
        {"epsilon_horizon_scale": 2.0, "delta_alpha": 0.001},
        seed=0,
    )
    model.snapshots = [snapshot]
    model.start_task(2, 100)
    epsilon_scaled = model.epsilon
    model.epsilon_horizon_scale = 1.0
    model.start_task(2, 100)
    epsilon_true = model.epsilon
    assert epsilon_scaled < epsilon_true


def test_akloms_no_restart_preserves_cumulative_loss() -> None:
    """The no-restart ablation keeps the old members' cumulative losses."""
    model = AKLOMS(
        2,
        "classification",
        {"tau": 1.0, "restart": False},
        seed=0,
    )
    first = LinearSnapshot(u=np.array([1.0, 0.0]), s=1.0)
    second = LinearSnapshot(u=np.array([0.0, 1.0]), s=1.0)
    model.knowledge_base = [first, second]
    model.cover_indices = [0]
    model.start_task(1, 10)
    model.meta.E[0] = 5.0
    model.cover_indices = [0, 1]
    model._rebuild_meta(preserve=True)
    assert model.meta.E[0] == 5.0
    assert model.meta.E[1] == 0.0


def _trace() -> TaskTrace:
    """Build a hand-computed trace for the decomposition test."""
    return TaskTrace(
        task_index=1,
        task_id="toy",
        X=np.array([[1.0], [1.0]]),
        y=np.array([1.0, -1.0]),
        alpha=np.array([0.5, 0.5]),
        current_pred=np.array([2.0, 0.0]),
        meta_pred=np.array([0.0, -2.0]),
        final_pred=np.array([1.0, -1.0]),
        current_loss=np.array([0.0, 1.0]),
        meta_loss=np.array([1.0, 1.0]),
        member_pred=np.array([[0.0], [-2.0]]),
        member_loss=np.array([[1.0], [1.0]]),
        weight_norm=np.array([1.0, 1.0]),
        cover_size=np.array([1, 1]),
        cover_indices=[0],
        knowledge_size=1,
        n_features=1,
        epsilon=np.array([0.1, 0.1]),
        beta=np.array([[1.0], [1.0]]),
        restarts=np.array([0, 0]),
        cover_seconds=np.array([0.0, 0.0]),
        meta_predict_seconds=np.array([0.0, 0.0]),
    )


def test_decompose_task_values() -> None:
    """The surrogate, committee and deployed losses are computed as defined."""
    task = decompose_task(_trace(), "classification", "squared", "hinge")
    assert task.ace == 0.0
    assert task.deployed_loss == 0.0
    assert task.component_loss == 0.5
    assert task.surrogate == 0.75
    assert task.meta_regret == 0.0
    assert task.regret_bound == 0.0


def test_summarize_decomposition_keys() -> None:
    """The aggregate summary exposes the quantities used by the report."""
    summary = summarize_decomposition(
        [_trace()], "classification", "squared", "hinge"
    )
    assert summary["ace_mean"] == 0.0
    assert summary["surrogate_mean"] == 0.75
    assert summary["deployed_loss_mean"] == 0.0
    assert summary["n_samples"] == 2
