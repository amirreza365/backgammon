"""Immutable complete game and match state."""

from __future__ import annotations

from dataclasses import dataclass

from backgammon.core.board import Board
from backgammon.core.dice import DiceRoll
from backgammon.core.move import Move
from backgammon.core.player import Player


@dataclass(frozen=True, slots=True)
class GameState:
    """A game position, current roll choices, and optional match score."""

    board: Board
    player_on_roll: Player = Player.WHITE
    dice_roll: DiceRoll | None = None
    turn_options: tuple[tuple[Move, ...], ...] = ()
    last_roll: DiceRoll | None = None
    scores: tuple[int, int] = (0, 0)
    match_target: int | None = None
    winner: Player | None = None
    points_awarded: int = 0
    match_winner: Player | None = None

    def __post_init__(self) -> None:
        if len(self.scores) != 2 or any(score < 0 for score in self.scores):
            raise ValueError("scores must contain two non-negative values (white, black).")
        if self.match_target is not None and self.match_target < 1:
            raise ValueError("match_target must be a positive integer or None.")
        if self.winner is None and self.points_awarded != 0:
            raise ValueError("points_awarded is only valid after a game has been won.")

    @classmethod
    def new_game(
        cls,
        first_player: Player = Player.WHITE,
        match_target: int | None = None,
        scores: tuple[int, int] = (0, 0),
        board: Board | None = None,
    ) -> GameState:
        """Create a fresh game, optionally continuing an existing match score."""
        match_winner = None
        if match_target is not None:
            for player in Player:
                if scores[player.index] >= match_target:
                    match_winner = player
                    break
        return cls(
            board=board or Board.standard(),
            player_on_roll=first_player,
            scores=scores,
            match_target=match_target,
            match_winner=match_winner,
        )
