"""Offline neural evaluator agent backed by a local NumPy checkpoint."""

from __future__ import annotations

import random
from time import perf_counter

import numpy as np

from backgammon.agents.base_agent import AgentDecision, BaseAgent
from backgammon.core.board import Board
from backgammon.core.game_state import GameState
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from backgammon.intelligence.decision_engine import DecisionEngine
from backgammon.intelligence.model_manager import ModelManager
from backgammon.intelligence.neural_network import NeuralNetwork
from backgammon.intelligence.position_analyzer import PositionAnalyzer


class NeuralAgent(BaseAgent):
    """Rank legal turns with a locally loaded position-evaluation network."""

    name = "Neural Agent"

    def __init__(
        self,
        model_path: str | None = None,
        *,
        network: NeuralNetwork | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self._network = network or ModelManager.load(model_path)
        self._rng = rng or random.Random()

    def choose_turn(self, state: GameState) -> AgentDecision:
        started = perf_counter()
        if state.dice_roll is None or not state.turn_options:
            raise BackgammonError("Neural Agent requires a state with legal turn options.")
        comparisons = DecisionEngine.compare_turns(
            state, self._score_position, batch_scorer=self._score_positions,
        )
        best_score = comparisons[0].score
        best = [candidate for candidate in comparisons if candidate.score == best_score]
        selected = self._rng.choice(best)
        elapsed_ms = (perf_counter() - started) * 1000
        return AgentDecision(
            player=state.player_on_roll,
            moves=selected.moves,
            evaluation_score=selected.score,
            candidates_evaluated=len(comparisons),
            elapsed_ms=elapsed_ms,
            explanation=(
                f"The local neural model compared {len(comparisons)} legal complete turns."
            ),
        )

    def _score_position(self, board: Board, player: Player) -> float:
        return float(self._network.predict(PositionAnalyzer.encode(board, player)))

    def _score_positions(self, boards: tuple[Board, ...], player: Player) -> tuple[float, ...]:
        features = np.stack([PositionAnalyzer.encode(board, player) for board in boards], axis=0)
        scores = self._network.predict(features)
        return tuple(float(score) for score in scores)
