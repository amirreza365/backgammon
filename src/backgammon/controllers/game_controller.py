"""Small stateful adapter between application flows and the pure game engine."""

from __future__ import annotations

import random

from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.core.game_state import GameState
from backgammon.core.move import Move


class GameController:
    """Own the current immutable GameState and delegate every rule to GameEngine."""

    def __init__(self, state: GameState) -> None:
        self._state = state

    @property
    def state(self) -> GameState:
        """Current game state."""
        return self._state

    @property
    def legal_moves(self) -> tuple[Move, ...]:
        """Currently available moves, empty when the player must roll."""
        return GameEngine.legal_moves(self._state)

    def roll_dice(
        self,
        roll: DiceRoll | None = None,
        rng: random.Random | random.SystemRandom | None = None,
    ) -> GameState:
        """Roll for the current player and update the controlled state."""
        self._state = GameEngine.roll_dice(self._state, roll=roll, rng=rng)
        return self._state

    def play(self, move: Move) -> GameState:
        """Play a legal move and update the controlled state."""
        self._state = GameEngine.apply_move(self._state, move)
        return self._state

    def replace_state(self, state: GameState) -> None:
        """Replace the state after loading or starting another game."""
        self._state = state
