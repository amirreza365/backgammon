"""Match score and game lifecycle coordination."""

from __future__ import annotations

from dataclasses import dataclass

from backgammon.core.game_engine import GameEngine
from backgammon.core.game_state import GameState
from backgammon.core.player import Player
from backgammon.errors import BackgammonError


@dataclass(slots=True)
class MatchController:
    """Track match target, accumulated scores, and completed game count."""

    target: int | None = None
    scores: tuple[int, int] = (0, 0)
    games_played: int = 0

    def __post_init__(self) -> None:
        if self.target is not None and self.target < 1:
            raise ValueError("Match target must be positive or None.")
        if len(self.scores) != 2 or any(score < 0 for score in self.scores):
            raise ValueError("Match scores must be two non-negative values.")
        if self.games_played < 0:
            raise ValueError("games_played cannot be negative.")

    @property
    def winner(self) -> Player | None:
        """Return the player who reached the match target, if any."""
        if self.target is None:
            return None
        return next((p for p in Player if self.scores[p.index] >= self.target), None)

    def new_game(self, first_player: Player = Player.WHITE) -> GameState:
        """Create the next game using the current match scores."""
        if self.winner is not None:
            raise BackgammonError("The match is already over.")
        return GameEngine.new_game(
            first_player=first_player,
            match_target=self.target,
            scores=self.scores,
        )

    def record_result(self, result: GameState) -> None:
        """Accept a completed game's score exactly once."""
        if result.winner is None:
            raise BackgammonError("Cannot record a game that has not finished.")
        if result.match_target != self.target:
            raise BackgammonError("Game result belongs to a different match target.")
        expected = list(self.scores)
        expected[result.winner.index] += result.points_awarded
        if tuple(expected) != result.scores:
            raise BackgammonError("Game result score does not follow the current match score.")
        self.scores = result.scores
        self.games_played += 1
