"""Extract interpretable position statistics and neural input features."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from backgammon.core.board import Board
from backgammon.core.player import Player


@dataclass(frozen=True, slots=True)
class PositionFeatures:
    """Useful race, contact, and safety statistics for one player's view."""

    pip_count: int
    bar_checkers: int
    borne_off: int
    home_checkers: int
    made_points: int
    home_made_points: int
    blots: int
    threatened_dice: int


class PositionAnalyzer:
    """Analyze a board consistently for heuristics and the neural model."""

    INPUT_SIZE = 196
    FEATURE_VERSION = 1

    @classmethod
    def analyze(cls, board: Board, player: Player) -> PositionFeatures:
        """Summarize pip count, home structure, bars, and blot exposure."""
        home = range(0, 6) if player is Player.WHITE else range(18, 24)
        made_points = 0
        home_made = 0
        blots = 0
        threats = 0
        home_checkers = 0

        for point in range(24):
            count = board.count_at(point, player)
            if point in home:
                home_checkers += count
            if count >= 2:
                made_points += 1
                if point in home:
                    home_made += 1
            elif count == 1:
                blots += 1
                threats += cls._threatened_dice(board, player, point)

        return PositionFeatures(
            pip_count=cls.pip_count(board, player),
            bar_checkers=board.bar[player.index],
            borne_off=board.off[player.index],
            home_checkers=home_checkers,
            made_points=made_points,
            home_made_points=home_made,
            blots=blots,
            threatened_dice=threats,
        )

    @staticmethod
    def pip_count(board: Board, player: Player) -> int:
        """Count pips remaining, including 25 pips for each checker on the bar."""
        if player is Player.WHITE:
            pips = sum(board.count_at(point, player) * (point + 1) for point in range(24))
        else:
            pips = sum(board.count_at(point, player) * (24 - point) for point in range(24))
        return pips + board.bar[player.index] * 25

    @classmethod
    def encode(cls, board: Board, player: Player) -> np.ndarray:
        """Encode a player-relative board as 196 normalized float32 values."""
        result: list[float] = []
        for relative_point in range(24):
            actual_point = relative_point if player is Player.WHITE else 23 - relative_point
            for side in (player, player.opponent):
                count = board.count_at(actual_point, side)
                result.extend((
                    min(count, 1),
                    min(max(count - 1, 0), 1),
                    min(max(count - 2, 0), 2) / 2,
                    max(count - 4, 0) / 11,
                ))
        result.extend((
            board.bar[player.index] / 15,
            board.off[player.index] / 15,
            board.bar[player.opponent.index] / 15,
            board.off[player.opponent.index] / 15,
        ))
        return np.asarray(result, dtype=np.float32)

    @staticmethod
    def _threatened_dice(board: Board, player: Player, target: int) -> int:
        opponent = player.opponent
        threatened: set[int] = set()
        for die in range(1, 7):
            source = target + int(opponent) * die
            if 0 <= source < 24 and board.count_at(source, opponent):
                threatened.add(die)
            if board.bar[opponent.index]:
                entry = 24 - die if opponent is Player.WHITE else die - 1
                if entry == target:
                    threatened.add(die)
        return len(threatened)
