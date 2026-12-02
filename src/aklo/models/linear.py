"""Online linear predictors with lazy weight decay.

The paper updates the current predictor as

    w_{i+1} = (1 - lambda * eta) w_i - eta * grad(loss)

For sparse data (Spam has 152,543 features), multiplying the full weight
vector by the decay factor at every step is wasteful. We store the effective
weights as ``s * u`` and apply the decay to the scalar ``s`` only. Non-zero
coordinates of ``u`` are updated lazily. The representation is exact.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy import sparse


def _dot(weights: np.ndarray, x: Any) -> float:
    """Compute ``weights @ x`` for a dense or single-row sparse vector."""
    if sparse.issparse(x):
        row = x.tocsr()
        if row.shape[0] != 1:
            row = row.reshape(1, -1)
        return float(row.data @ weights[row.indices])
    return float(np.dot(weights, np.asarray(x).ravel()))


def _nonzero(x: Any) -> tuple[np.ndarray, np.ndarray]:
    """Return the indices and values of the non-zero entries of ``x``."""
    if sparse.issparse(x):
        row = x.tocsr()
        if row.shape[0] != 1:
            row = row.reshape(1, -1)
        return row.indices, row.data
    values = np.asarray(x).ravel()
    indices = np.flatnonzero(values)
    return indices, values[indices]


@dataclass
class LinearSnapshot:
    """Immutable copy of a linear predictor."""

    u: np.ndarray
    s: float
    task_id: str | None = None
    category: str | None = None

    def predict(self, x: Any) -> float:
        """Return the frozen linear prediction for one observation."""
        return self.s * _dot(self.u, x)

    @property
    def weights(self) -> np.ndarray:
        """Return the effective weight vector ``s * u``."""
        return self.s * self.u


class OnlineLinearModel:
    """Online linear predictor for hinge or absolute loss."""

    def __init__(
        self,
        dim: int,
        loss: str = "hinge",
        eta: float = 1.0,
        lambda_: float = 0.001,
        eta_schedule: str = "constant",
        project_radius: float | None = None,
        eta_lambda: float | None = None,
    ) -> None:
        """Initialize an all-zero predictor with the chosen loss and rates.

        ``eta_schedule="inverse"`` implements the theorem's
        ``eta_i = 1 / (i * lambda)`` schedule; the default keeps the constant
        Section 6 learning rate.  ``project_radius`` enables the Euclidean
        projection onto ``||w|| <= project_radius`` after every update, which
        the theorem assumes but the Section 6 implementation omits.
        ``eta_lambda`` overrides the scale used by the inverse schedule
        without changing the regularization strength ``lambda_``; this is used
        by the factorial design to separate the learning-rate schedule from the
        lambda assumption.
        """
        if loss not in {"hinge", "absolute"}:
            raise ValueError(f"Unknown loss: {loss}")
        if eta_schedule not in {"constant", "inverse"}:
            raise ValueError(f"Unknown eta schedule: {eta_schedule}")
        self.dim = int(dim)
        self.loss = loss
        self.eta = float(eta)
        self.lambda_ = float(lambda_)
        self.eta_schedule = eta_schedule
        self.eta_lambda = None if eta_lambda is None else float(eta_lambda)
        self.project_radius = (
            None if project_radius is None else float(project_radius)
        )
        self.u = np.zeros(self.dim, dtype=np.float64)
        self.s = 1.0
        self.n_updates = 0

    def effective_eta(self) -> float:
        """Return the learning rate for the next update.

        The theorem-faithful schedule uses the one-based step count within the
        task, ``eta_i = 1 / (i * lambda)``.  The constant schedule returns the
        configured ``eta``.  When ``eta_lambda`` is set, it replaces
        ``lambda_`` in the inverse schedule only.
        """
        if self.eta_schedule == "inverse":
            step = float(self.n_updates + 1)
            scale = self.eta_lambda if self.eta_lambda is not None else self.lambda_
            if scale <= 0.0:
                return self.eta
            return 1.0 / (step * scale)
        return self.eta

    def project(self) -> None:
        """Project the effective weights onto the configured Euclidean ball.

        The lazy representation stores ``w = s * u``, so scaling ``u`` by
        ``R / ||w||`` is enough.  When no radius is configured this is a no-op.
        """
        if self.project_radius is None:
            return
        norm = abs(self.s) * float(np.linalg.norm(self.u))
        if norm > self.project_radius > 0.0:
            self.u *= self.project_radius / norm

    def predict(self, x: Any) -> float:
        """Return the current linear prediction for one observation."""
        return self.s * _dot(self.u, x)

    def _apply_decay(self) -> None:
        """Apply the lazy weight decay to the scale factor ``s``."""
        decay = 1.0 - self.lambda_ * self.effective_eta()
        if decay <= 0.0:
            self.u.fill(0.0)
            self.s = 1.0
            return
        self.s *= decay
        if self.s < 1e-12:
            self.u *= self.s
            self.s = 1.0

    def update(self, x: Any, y: float) -> None:
        """Apply one online gradient step for the configured loss.

        The prediction is computed with the current weights, the lazy weight
        decay is applied to the scale factor, and the non-zero coordinates of
        ``x`` are updated.  Hinge loss updates only when ``y * prediction < 1``;
        absolute loss uses the sign of the residual.

        Parameters
        ----------
        x : Any
            One feature vector, dense or single-row sparse.
        y : float
            Observed label or target.

        Returns
        -------
        None
            The predictor is updated in place.
        """
        prediction = self.predict(x)
        if self.loss == "hinge":
            coefficient = -float(y) if float(y) * prediction < 1.0 else 0.0
        else:
            difference = float(y) - prediction
            coefficient = -float(np.sign(difference)) if difference != 0.0 else 0.0

        self._apply_decay()
        if coefficient != 0.0:
            indices, values = _nonzero(x)
            self.u[indices] -= (
                self.effective_eta() * coefficient * values / self.s
            )
        self.project()
        self.n_updates += 1

    def snapshot(self, task_id: str | None = None, category: str | None = None) -> LinearSnapshot:
        """Create an immutable snapshot of the current predictor.

        Parameters
        ----------
        task_id : str | None, optional
            Task identifier stored with the snapshot.
        category : str | None, optional
            Optional task category stored with the snapshot.

        Returns
        -------
        LinearSnapshot
            A copy of the current weights and scale, safe to retain after the
            live model is updated further.
        """
        return LinearSnapshot(
            u=self.u.copy(),
            s=float(self.s),
            task_id=task_id,
            category=category,
        )

    def load_snapshot(self, snapshot: LinearSnapshot) -> None:
        """Replace the current weights with a saved snapshot."""
        self.u = snapshot.u.copy()
        self.s = float(snapshot.s)
        self.n_updates = 0

    @property
    def weights(self) -> np.ndarray:
        """Return the effective weight vector ``s * u``."""
        return self.s * self.u

    def norm(self) -> float:
        """Return the Euclidean norm of the effective weight vector."""
        return abs(self.s) * float(np.linalg.norm(self.u))
