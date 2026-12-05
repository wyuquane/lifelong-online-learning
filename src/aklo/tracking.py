"""Weights & Biases tracking wrapper.

The wrapper centralizes every W&B call. It supports online, offline and
disabled modes; tests use ``WANDB_MODE=disabled`` or ``enabled=False``.
"""

from __future__ import annotations

import os
from typing import Any

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dotenv is a project dependency
    load_dotenv = None


class WandbLogger:
    """Small wrapper around ``wandb.init`` / ``wandb.log``."""

    def __init__(
        self,
        config: dict[str, Any],
        run_name: str,
        group: str,
        tags: list[str] | None = None,
        enabled: bool = True,
    ) -> None:
        """Store the run metadata and resolve the effective W&B mode."""
        if load_dotenv is not None:
            load_dotenv()
        self.config = config
        self.run_name = run_name
        self.group = group
        self.tags = tags or []
        mode = os.getenv("WANDB_MODE", config.get("wandb", {}).get("mode", "online"))
        self.enabled = enabled and mode != "disabled"
        self.mode = mode
        self.run = None

    @property
    def url(self) -> str | None:
        """Return the W&B run URL, or ``None`` when tracking is disabled."""
        if self.run is None:
            return None
        return getattr(self.run, "url", None)

    @property
    def run_id(self) -> str | None:
        """Return the W&B run identifier, or ``None`` when disabled."""
        if self.run is None:
            return None
        return getattr(self.run, "id", None)

    @property
    def run_dir(self) -> str | None:
        """Return the local W&B run directory, or ``None`` when disabled."""
        if self.run is None:
            return None
        return getattr(self.run, "dir", None)

    def init(self) -> None:
        """Start a W&B run, falling back to local-only mode on failure.

        The effective mode comes from ``WANDB_MODE`` or the ``wandb.mode``
        config entry.  If initialization fails, the logger disables itself and
        the run continues with local JSON output.

        Returns
        -------
        None
            The logger's ``run`` and ``enabled`` fields are updated in place.
        """
        if not self.enabled:
            return
        import wandb

        wandb_config = self.config.get("wandb", {})
        try:
            self.run = wandb.init(
                project=wandb_config.get("project", "AKLO-lifelong-online-learning"),
                entity=wandb_config.get("entity", "AI-Athena-Lab"),
                name=self.run_name,
                group=self.group,
                job_type="repro",
                config=self.config,
                tags=self.tags,
                mode=self.mode,
            )
        except Exception as error:  # pragma: no cover - network-dependent
            print(f"[wandb] Could not initialize run ({error}); continuing without W&B.")
            self.enabled = False
            self.run = None

    def define_metric(self, pattern: str, step_metric: str) -> None:
        """Declare a custom W&B metric and its step axis."""
        if self.enabled and self.run is not None:
            self.run.define_metric(pattern, step_metric=step_metric)

    def log(self, data: dict[str, Any], step: int | None = None) -> None:
        """Log one metric dictionary at an optional step."""
        if self.enabled and self.run is not None:
            self.run.log(data, step=step)

    def log_summary(self, data: dict[str, Any]) -> None:
        """Write final metrics to the W&B run summary."""
        if self.enabled and self.run is not None:
            for key, value in data.items():
                self.run.summary[key] = value

    def finish(self) -> None:
        """Close the W&B run if one was started."""
        if self.enabled and self.run is not None:
            self.run.finish()
