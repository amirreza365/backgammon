"""Persist user-facing interface preferences as local JSON."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from backgammon.utils.config import runtime_data_path


@dataclass(frozen=True, slots=True)
class UserSettings:
    """Language and agent animation preferences."""

    language: str = "en"
    agent_speed: str = "normal"

    def __post_init__(self) -> None:
        if self.language not in {"en", "fa"}:
            raise ValueError("language must be 'en' or 'fa'")
        if self.agent_speed not in {"slow", "normal", "fast"}:
            raise ValueError("agent_speed must be slow, normal, or fast")


class SettingsStore:
    """Read and atomically write local GUI preferences."""

    DEFAULT_PATH = runtime_data_path("settings.json")

    @classmethod
    def load(cls, path: str | Path | None = None) -> UserSettings:
        """Load preferences, falling back to stable defaults for missing/corrupt files."""
        source = Path(path) if path is not None else cls.DEFAULT_PATH
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return UserSettings()
            return UserSettings(
                language=data.get("language", "en"),
                agent_speed=data.get("agent_speed", "normal"),
            )
        except FileNotFoundError:
            return UserSettings()
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return UserSettings()

    @classmethod
    def save(cls, settings: UserSettings, path: str | Path | None = None) -> None:
        """Save preferences atomically without losing Persian Unicode text."""
        destination = Path(path) if path is not None else cls.DEFAULT_PATH
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=destination.parent,
                prefix=f".{destination.name}.", suffix=".tmp", delete=False,
            ) as stream:
                temporary = stream.name
                json.dump(asdict(settings), stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
