"""Small NumPy MLP for local, offline backgammon position evaluation."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import numpy as np

from backgammon.errors import BackgammonError
from backgammon.intelligence.position_analyzer import PositionAnalyzer


class NeuralNetwork:
    """A 196-64-32-1 ReLU network trained and evaluated with NumPy."""

    INPUT_SIZE = PositionAnalyzer.INPUT_SIZE
    HIDDEN_1 = 64
    HIDDEN_2 = 32
    MODEL_VERSION = 1

    def __init__(self, seed: int = 0, target_scale: float = 50.0) -> None:
        if target_scale <= 0:
            raise ValueError("target_scale must be positive.")
        rng = np.random.default_rng(seed)
        self.target_scale = float(target_scale)
        self.metadata: dict[str, object] = {}
        self.w1 = rng.normal(0.0, np.sqrt(2 / self.INPUT_SIZE), (self.INPUT_SIZE, self.HIDDEN_1)).astype(np.float32)
        self.b1 = np.zeros(self.HIDDEN_1, dtype=np.float32)
        self.w2 = rng.normal(0.0, np.sqrt(2 / self.HIDDEN_1), (self.HIDDEN_1, self.HIDDEN_2)).astype(np.float32)
        self.b2 = np.zeros(self.HIDDEN_2, dtype=np.float32)
        self.w3 = rng.normal(0.0, np.sqrt(1 / self.HIDDEN_2), (self.HIDDEN_2, 1)).astype(np.float32)
        self.b3 = np.zeros(1, dtype=np.float32)

    def predict(self, features: np.ndarray) -> float | np.ndarray:
        """Predict an unscaled position score for one or more feature vectors."""
        values = np.asarray(features, dtype=np.float32)
        single = values.ndim == 1
        if single:
            values = values.reshape(1, -1)
        if values.ndim != 2 or values.shape[1] != self.INPUT_SIZE:
            raise ValueError(f"features must have shape (N, {self.INPUT_SIZE}).")
        hidden_1 = np.maximum(values @ self.w1 + self.b1, 0.0)
        hidden_2 = np.maximum(hidden_1 @ self.w2 + self.b2, 0.0)
        predictions = (hidden_2 @ self.w3 + self.b3).reshape(-1) * self.target_scale
        return float(predictions[0]) if single else predictions

    def fit(
        self,
        features: np.ndarray,
        targets: np.ndarray,
        *,
        epochs: int = 100,
        batch_size: int = 128,
        learning_rate: float = 0.001,
        seed: int = 0,
    ) -> tuple[float, float]:
        """Train by mini-batch MSE and return initial/final score-space loss."""
        x = np.asarray(features, dtype=np.float32)
        y = np.asarray(targets, dtype=np.float32).reshape(-1, 1)
        if x.ndim != 2 or x.shape[1] != self.INPUT_SIZE or x.shape[0] != y.shape[0] or not x.shape[0]:
            raise ValueError(f"Training data must have shape (N, {self.INPUT_SIZE}) with N targets.")
        if epochs < 1 or batch_size < 1 or learning_rate <= 0:
            raise ValueError("epochs, batch_size, and learning_rate must be positive.")
        if not np.isfinite(x).all() or not np.isfinite(y).all():
            raise ValueError("Training data must contain only finite numbers.")

        normalized_targets = y / self.target_scale
        initial_loss = self._loss(x, normalized_targets) * self.target_scale**2
        rng = np.random.default_rng(seed)
        for _ in range(epochs):
            order = rng.permutation(x.shape[0])
            for start in range(0, x.shape[0], batch_size):
                indices = order[start : start + batch_size]
                batch_x = x[indices]
                batch_y = normalized_targets[indices]

                z1 = batch_x @ self.w1 + self.b1
                h1 = np.maximum(z1, 0.0)
                z2 = h1 @ self.w2 + self.b2
                h2 = np.maximum(z2, 0.0)
                output = h2 @ self.w3 + self.b3

                d_output = 2.0 * (output - batch_y) / batch_x.shape[0]
                grad_w3 = h2.T @ d_output
                grad_b3 = d_output.sum(axis=0)
                d_h2 = d_output @ self.w3.T
                d_z2 = d_h2 * (z2 > 0)
                grad_w2 = h1.T @ d_z2
                grad_b2 = d_z2.sum(axis=0)
                d_h1 = d_z2 @ self.w2.T
                d_z1 = d_h1 * (z1 > 0)
                grad_w1 = batch_x.T @ d_z1
                grad_b1 = d_z1.sum(axis=0)

                for parameter, gradient in (
                    (self.w3, grad_w3), (self.b3, grad_b3),
                    (self.w2, grad_w2), (self.b2, grad_b2),
                    (self.w1, grad_w1), (self.b1, grad_b1),
                ):
                    parameter -= learning_rate * gradient

        final_loss = self._loss(x, normalized_targets) * self.target_scale**2
        self.metadata["training_samples"] = int(x.shape[0])
        self.metadata["training_epochs"] = epochs
        return float(initial_loss), float(final_loss)

    def save(self, path: str | Path) -> None:
        """Write model weights and metadata in a non-pickle NumPy archive."""
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "wb", dir=destination.parent,
                prefix=f".{destination.name}.", suffix=".tmp", delete=False,
            ) as stream:
                temporary = stream.name
                np.savez_compressed(
                    stream,
                    model_version=np.asarray(self.MODEL_VERSION, dtype=np.int32),
                    feature_version=np.asarray(PositionAnalyzer.FEATURE_VERSION, dtype=np.int32),
                    target_scale=np.asarray(self.target_scale, dtype=np.float32),
                    metadata=np.asarray(json.dumps(self.metadata, sort_keys=True)),
                    w1=self.w1, b1=self.b1, w2=self.w2, b2=self.b2, w3=self.w3, b3=self.b3,
                )
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        except (OSError, ValueError, TypeError) as exc:
            raise BackgammonError(f"Could not save neural model to '{destination}': {exc}") from exc
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    @classmethod
    def load(cls, path: str | Path) -> NeuralNetwork:
        """Load a compatible local NumPy model without enabling pickle loading."""
        source = Path(path)
        try:
            with np.load(source, allow_pickle=False) as archive:
                if int(archive["model_version"]) != cls.MODEL_VERSION:
                    raise ValueError("Unsupported neural model version.")
                if int(archive["feature_version"]) != PositionAnalyzer.FEATURE_VERSION:
                    raise ValueError("Unsupported model feature version.")
                network = cls(target_scale=float(archive["target_scale"]))
                for name, shape in (
                    ("w1", (cls.INPUT_SIZE, cls.HIDDEN_1)),
                    ("b1", (cls.HIDDEN_1,)),
                    ("w2", (cls.HIDDEN_1, cls.HIDDEN_2)),
                    ("b2", (cls.HIDDEN_2,)),
                    ("w3", (cls.HIDDEN_2, 1)),
                    ("b3", (1,)),
                ):
                    value = np.asarray(archive[name], dtype=np.float32)
                    if value.shape != shape or not np.isfinite(value).all():
                        raise ValueError(f"Model parameter {name} has invalid shape or values.")
                    setattr(network, name, value.copy())
                network.metadata = json.loads(str(archive["metadata"]))
                if not isinstance(network.metadata, dict):
                    raise ValueError("Model metadata must be a JSON object.")
                return network
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise BackgammonError(f"Could not load neural model from '{source}': {exc}") from exc

    def _loss(self, features: np.ndarray, normalized_targets: np.ndarray) -> float:
        predictions = np.asarray(self.predict(features), dtype=np.float32).reshape(-1, 1) / self.target_scale
        return float(np.mean((predictions - normalized_targets) ** 2))
