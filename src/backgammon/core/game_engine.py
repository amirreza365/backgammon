"""Turn orchestration on top of the GUI-independent rules module."""

from __future__ import annotations

import random

from backgammon.core.board import Board
from backgammon.core.dice import DiceRoll
from backgammon.core.game_state import GameState
from backgammon.core.move import Move
from backgammon.core.player import Player
from backgammon.core.rules import BackgammonRules
from backgammon.errors import BackgammonError


class GameEngine:
    """Apply dice rolls and legal moves as immutable state transitions."""

    @staticmethod
    def new_game(
        first_player: Player = Player.WHITE,
        match_target: int | None = None,
        scores: tuple[int, int] = (0, 0),
        board: Board | None = None,
    ) -> GameState:
        """Create a game state, allowing a caller to provide its opening player."""
        return GameState.new_game(first_player, match_target, scores, board)

    @classmethod
    def start_with_opening_roll(
        cls,
        white_die: int,
        black_die: int,
        match_target: int | None = None,
        scores: tuple[int, int] = (0, 0),
    ) -> GameState:
        """Start a standard game: the higher opening die plays both shown values.

        If the opening dice tie, raise BackgammonError so the caller can reroll
        both players without changing the match score.
        """
        opening = DiceRoll(white_die, black_die)
        if white_die == black_die:
            raise BackgammonError("Opening dice tied; both players must roll again.")
        first_player = Player.WHITE if white_die > black_die else Player.BLACK
        state = cls.new_game(first_player, match_target, scores)
        return cls.roll_dice(state, opening)

    @staticmethod
    def roll_dice(
        state: GameState,
        roll: DiceRoll | None = None,
        rng: random.Random | random.SystemRandom | None = None,
    ) -> GameState:
        """Roll for the active player; automatically pass if no move is possible."""
        if state.winner is not None or state.match_winner is not None:
            raise BackgammonError("The game or match is already over.")
        if state.dice_roll is not None:
            raise BackgammonError("The current player's roll has not been fully played.")

        current_roll = roll or DiceRoll.roll(rng)
        options = BackgammonRules.legal_turns(state.board, state.player_on_roll, current_roll)
        if not options:
            return GameState(
                board=state.board,
                player_on_roll=state.player_on_roll.opponent,
                last_roll=current_roll,
                scores=state.scores,
                match_target=state.match_target,
            )
        return GameState(
            board=state.board,
            player_on_roll=state.player_on_roll,
            dice_roll=current_roll,
            turn_options=options,
            last_roll=current_roll,
            scores=state.scores,
            match_target=state.match_target,
        )

    @staticmethod
    def legal_moves(state: GameState) -> tuple[Move, ...]:
        """Return the currently permitted next moves."""
        return tuple(sorted(
            {option[0] for option in state.turn_options if option},
            key=lambda move: (move.from_point, move.to_point, move.die),
        ))

    @classmethod
    def apply_move(cls, state: GameState, move: Move) -> GameState:
        """Apply one permitted move, ending the turn or game when appropriate."""
        if state.dice_roll is None or not state.turn_options:
            raise BackgammonError("Roll the dice before moving a checker.")
        matching = tuple(option[1:] for option in state.turn_options if option and option[0] == move)
        if not matching:
            raise BackgammonError("That move is not legal in the current position.")

        board = state.board.apply_move(state.player_on_roll, move.from_point, move.to_point)
        player = state.player_on_roll
        if board.off[player.index] == 15:
            return cls._finish_game(state, board, player)

        if all(not tail for tail in matching):
            return GameState(
                board=board,
                player_on_roll=player.opponent,
                last_roll=state.dice_roll,
                scores=state.scores,
                match_target=state.match_target,
            )

        return GameState(
            board=board,
            player_on_roll=player,
            dice_roll=state.dice_roll,
            turn_options=matching,
            last_roll=state.dice_roll,
            scores=state.scores,
            match_target=state.match_target,
        )

    @staticmethod
    def _finish_game(state: GameState, board: Board, winner: Player) -> GameState:
        loser = winner.opponent
        if board.off[loser.index] > 0:
            multiplier = 1
        elif board.bar[loser.index] or any(
            board.count_at(point, loser)
            for point in (range(0, 6) if winner is Player.WHITE else range(18, 24))
        ):
            multiplier = 3
        else:
            multiplier = 2

        points_awarded = multiplier
        scores = list(state.scores)
        scores[winner.index] += points_awarded
        match_winner = (
            winner
            if state.match_target is not None and scores[winner.index] >= state.match_target
            else None
        )
        return GameState(
            board=board,
            player_on_roll=winner,
            last_roll=state.dice_roll,
            scores=tuple(scores),
            match_target=state.match_target,
            winner=winner,
            points_awarded=points_awarded,
            match_winner=match_winner,
        )
