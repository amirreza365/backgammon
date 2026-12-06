"""Typed application configuration loaded from environment variables."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from backgammon.errors import ConfigurationError


def runtime_data_path(*parts: str) -> Path:
    """Resolve writable runtime files to LocalAppData in frozen Windows builds."""
    if getattr(sys, "frozen", False) and os.name == "nt":
        root = Path(
            os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
        ) / "Backgammon"
        return root.joinpath(*parts)
    return Path(*parts)


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Settings needed to start the application and its logging."""

    log_level: str = "INFO"
    log_file: Path = field(default_factory=lambda: runtime_data_path("logs", "backgammon.log"))

    @classmethod
    def from_environment(cls) -> AppConfig:
        """Build configuration from BACKGAMMON_* environment variables."""
        level = os.environ.get("BACKGAMMON_LOG_LEVEL", "INFO").strip().upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ConfigurationError(
                "BACKGAMMON_LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL."
            )

        raw_log_file = os.environ.get(
            "BACKGAMMON_LOG_FILE", str(runtime_data_path("logs", "backgammon.log"))
        )
        if not raw_log_file.strip():
            raise ConfigurationError("BACKGAMMON_LOG_FILE cannot be empty.")

        return cls(log_level=level, log_file=Path(raw_log_file).expanduser())
