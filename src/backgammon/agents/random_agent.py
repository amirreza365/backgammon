"""Uniformly random legal-turn agent for smoke play and baselines."""

from __future__ import annotations

import random
from time import perf_counter

from backgammon.agents.base_agent import AgentDecision, BaseAgent
from backgammon.core.game_state import GameState
from backgammon.errors import BackgammonError


class RandomAgent(BaseAgent):
    """Choose uniformly among the engine's complete legal turn sequences."""

    name = "Random Agent"

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()

    def choose_turn(self, state: GameState) -> AgentDecision:
        started = perf_counter()
        options = tuple(option for option in state.turn_options if option)
        if state.dice_roll is None or not options:
            raise BackgammonError("Random Agent requires a state with legal turn options.")
        selected = self._rng.choice(options)
        elapsed_ms = (perf_counter() - started) * 1000
        return AgentDecision(
            player=state.player_on_roll,
            moves=selected,
            evaluation_score=None,
            candidates_evaluated=len(options),
            elapsed_ms=elapsed_ms,
            explanation="Selected uniformly from the legal complete turns.",
        )
