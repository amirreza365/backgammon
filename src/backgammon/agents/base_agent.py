"""Shared agent contract and decision report."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from backgammon.core.move import Move
from backgammon.core.player import Player
from backgammon.core.game_state import GameState


@dataclass(frozen=True, slots=True)
class AgentDecision:
    """A complete legal turn and measured information about its selection."""

    player: Player
    moves: tuple[Move, ...]
    evaluation_score: float | None
    candidates_evaluated: int
    elapsed_ms: float
    explanation: str
    win_probability: float | None = None


class BaseAgent(ABC):
    """Choose a complete legal turn without applying it to the game state."""

    name = "Base Agent"

    @abstractmethod
    def choose_turn(self, state: GameState) -> AgentDecision:
        """Select one of ``state.turn_options`` and report the decision."""
