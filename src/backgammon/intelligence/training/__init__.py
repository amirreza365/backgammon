"""Offline self-play, experience storage, and model evaluation."""

from backgammon.intelligence.training.self_play import (
    EvaluationReport,
    ExperienceBuffer,
    SelfPlayTrainer,
    TrainingReport,
)

__all__ = ["EvaluationReport", "ExperienceBuffer", "SelfPlayTrainer", "TrainingReport"]
