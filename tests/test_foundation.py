"""Tests for project configuration and application startup."""

from pathlib import Path
import sys

import pytest

from backgammon.errors import ConfigurationError
from backgammon.main import main, run
from backgammon.utils.config import AppConfig, runtime_data_path


def test_config_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BACKGAMMON_LOG_LEVEL", "debug")
    monkeypatch.setenv("BACKGAMMON_LOG_FILE", "runtime/app.log")

    config = AppConfig.from_environment()

    assert config.log_level == "DEBUG"
    assert config.log_file == Path("runtime/app.log")


def test_config_rejects_unknown_log_level(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BACKGAMMON_LOG_LEVEL", "VERBOSE")

    with pytest.raises(ConfigurationError, match="BACKGAMMON_LOG_LEVEL"):
        AppConfig.from_environment()


def test_application_startup_writes_log(tmp_path: Path) -> None:
    log_file = tmp_path / "logs" / "startup.log"

    assert run(AppConfig(log_file=log_file)) == 0
    assert "startup complete" in log_file.read_text(encoding="utf-8")


def test_frozen_windows_runtime_paths_use_local_app_data(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", r"C:\Users\tester\AppData\Local")

    assert runtime_data_path("logs", "app.log") == Path(
        r"C:\Users\tester\AppData\Local\Backgammon\logs\app.log"
    )


def test_self_check_validates_the_bundled_offline_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["backgammon", "--self-check"])

    assert main() == 0
