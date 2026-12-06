"""Local model discovery and loading; no network access is used."""

from __future__ import annotations

import sys
from pathlib import Path

from backgammon.errors import BackgammonError
from backgammon.intelligence.neural_network import NeuralNetwork


class ModelManager:
    """Resolve bundled project models and load NumPy checkpoints."""

    DEFAULT_MODEL = "heuristic_distilled_v1.npz"

    @classmethod
    def model_directory(cls) -> Path:
        """Return the repository's local pretrained-model directory."""
        if getattr(sys, "frozen", False):
            bundle_root = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
            return bundle_root / "models" / "pretrained"
        return Path(__file__).resolve().parents[3] / "models" / "pretrained"

    @classmethod
    def load(cls, path: str | Path | None = None) -> NeuralNetwork:
        """Load an explicit model path or the local default checkpoint."""
        model_path = Path(path) if path is not None else cls.model_directory() / cls.DEFAULT_MODEL
        if not model_path.is_file():
            raise BackgammonError(f"Local neural model was not found: '{model_path}'.")
        return NeuralNetwork.load(model_path)

    @classmethod
    def available_models(cls) -> tuple[Path, ...]:
        """List local NumPy checkpoints without scanning outside this project."""
        directory = cls.model_directory()
        if not directory.exists():
            return ()
        return tuple(sorted(directory.glob("*.npz")))
