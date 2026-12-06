"""Compare complete legal turns with a supplied position evaluator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol

from backgammon.core.board import Board
from backgammon.core.game_engine import GameEngine
from backgammon.core.game_state import GameState
from backgammon.core.move import Move
from backgammon.core.player import Player
from backgammon.errors import BackgammonError


class BoardScorer(Protocol):
    def __call__(self, board: Board, player: Player) -> float: ...


class BatchBoardScorer(Protocol):
    def __call__(self, boards: tuple[Board, ...], player: Player) -> tuple[float, ...]: ...


@dataclass(frozen=True, slots=True)
class TurnEvaluation:
    """One legal complete turn and its final-position score."""

    moves: tuple[Move, ...]
    score: float
    resulting_state: GameState


class DecisionEngine:
    """Apply every legal turn and rank its resulting board positions."""

    @staticmethod
    def compare_turns(
        state: GameState,
        scorer: BoardScorer,
        *,
        batch_scorer: BatchBoardScorer | None = None,
    ) -> tuple[TurnEvaluation, ...]:
        """Evaluate every legal turn and return results from best to worst."""
        if state.dice_roll is None or not state.turn_options:
            raise BackgammonError("Move comparison requires an active roll and legal turns.")
        evaluated: list[TurnEvaluation | None] = []
        batch_indices: list[int] = []
        batch_boards: list[Board] = []
        for turn in state.turn_options:
            if not turn:
                continue
            result = state
            for move in turn:
                result = GameEngine.apply_move(result, move)
                if result.winner is not None:
                    break
            if result.winner is state.player_on_roll:
                score = 10_000.0
            elif result.winner is not None:
                score = -10_000.0
            else:
                if batch_scorer is None:
                    score = float(scorer(result.board, state.player_on_roll))
                else:
                    batch_indices.append(len(evaluated))
                    batch_boards.append(result.board)
                    score = 0.0
            evaluated.append(TurnEvaluation(turn, score, result))
        if batch_scorer is not None and batch_boards:
            scores = batch_scorer(tuple(batch_boards), state.player_on_roll)
            if len(scores) != len(batch_boards):
                raise ValueError("Batch scorer must return one score per board.")
            for index, score in zip(batch_indices, scores, strict=True):
                candidate = evaluated[index]
                assert candidate is not None
                evaluated[index] = TurnEvaluation(candidate.moves, float(score), candidate.resulting_state)
        complete = [candidate for candidate in evaluated if candidate is not None]
        return tuple(sorted(
            complete,
            key=lambda item: (
                -item.score,
                tuple((move.from_point, move.to_point, move.die) for move in item.moves),
            ),
        ))
