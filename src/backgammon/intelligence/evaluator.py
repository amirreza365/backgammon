"""Position evaluation with explainable baseline features."""

from __future__ import annotations

from dataclasses import dataclass

from backgammon.core.board import Board
from backgammon.core.player import Player
from backgammon.intelligence.position_analyzer import PositionAnalyzer, PositionFeatures


@dataclass(frozen=True, slots=True)
class EvaluationBreakdown:
    """Score components and total for one player's perspective."""

    pip_progress: float
    borne_off: float
    bar_pressure: float
    made_points: float
    blot_safety: float
    total: float


class PositionEvaluator:
    """Estimate board strength using interpretable, symmetric features."""

    def analyze(self, board: Board, player: Player) -> PositionFeatures:
        """Return the position statistics used by the evaluator."""
        return PositionAnalyzer.analyze(board, player)

    def breakdown(self, board: Board, player: Player) -> EvaluationBreakdown:
        """Return each weighted feature contribution and the combined score."""
        own = self.analyze(board, player)
        opponent = self.analyze(board, player.opponent)
        components = (
            (opponent.pip_count - own.pip_count) * 0.20,
            (own.borne_off - opponent.borne_off) * 3.0,
            (opponent.bar_checkers - own.bar_checkers) * 7.0,
            (own.made_points - opponent.made_points) * 1.5,
            (
                (opponent.blots + 0.6 * opponent.threatened_dice)
                - (own.blots + 0.6 * own.threatened_dice)
            ) * 0.75,
        )
        return EvaluationBreakdown(*components, sum(components))

    def evaluate(self, board: Board, player: Player) -> float:
        """Return a higher-is-better position score from ``player``'s view."""
        return self.breakdown(board, player).total
