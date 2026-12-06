"""One-ply board evaluation agent with an adjustable decision-noise level."""

from __future__ import annotations

import random
from time import perf_counter

from backgammon.agents.base_agent import AgentDecision, BaseAgent
from backgammon.core.board import Board
from backgammon.core.game_state import GameState
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from backgammon.intelligence.decision_engine import DecisionEngine
from backgammon.intelligence.evaluator import PositionEvaluator


class HeuristicAgent(BaseAgent):
    """Score each legal turn using race progress, hits, anchors, and blots."""

    name = "Heuristic Agent"

    def __init__(self, difficulty: int = 3, rng: random.Random | None = None) -> None:
        if not 1 <= difficulty <= 5:
            raise ValueError("Difficulty must be between 1 and 5.")
        self.difficulty = difficulty
        self._rng = rng or random.Random()
        self._evaluator = PositionEvaluator()

    def choose_turn(self, state: GameState) -> AgentDecision:
        started = perf_counter()
        options = tuple(option for option in state.turn_options if option)
        if state.dice_roll is None or not options:
            raise BackgammonError("Heuristic Agent requires a state with legal turn options.")

        comparisons = DecisionEngine.compare_turns(state, self._evaluator.evaluate)
        scored: list[tuple[float, float, tuple]] = []
        for candidate in comparisons:
            raw_score = candidate.score
            noise = self._rng.gauss(0.0, (5 - self.difficulty) * 1.5)
            scored.append((raw_score + noise, raw_score, candidate.moves))

        best_rank = max(candidate[0] for candidate in scored)
        best = [candidate for candidate in scored if candidate[0] == best_rank]
        _, raw_score, turn = self._rng.choice(best)
        elapsed_ms = (perf_counter() - started) * 1000
        return AgentDecision(
            player=state.player_on_roll,
            moves=turn,
            evaluation_score=raw_score,
            candidates_evaluated=len(options),
            elapsed_ms=elapsed_ms,
            explanation=(
                f"Compared {len(options)} legal turns using race progress, "
                "borne-off checkers, hits, made points, and blot exposure."
            ),
        )

    @classmethod
    def evaluate(cls, board: Board, player: Player) -> float:
        """Return a higher-is-better score from ``player``'s perspective."""
        return PositionEvaluator().evaluate(board, player)
