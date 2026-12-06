"""Standard backgammon move generation and mandatory-dice rules."""

from __future__ import annotations

from backgammon.core.board import Board
from backgammon.core.dice import DiceRoll
from backgammon.core.move import BAR, OFF, Move
from backgammon.core.player import Player

Turn = tuple[Move, ...]


class BackgammonRules:
    """Generate all maximal legal plays for a board, player, and dice roll."""

    @classmethod
    def legal_turns(cls, board: Board, player: Player, roll: DiceRoll) -> tuple[Turn, ...]:
        """Return every legal maximal turn, enforcing both-dice and higher-die rules."""
        orders = (roll.dice,) if roll.first == roll.second else (roll.dice, roll.dice[::-1])
        turns: set[Turn] = set()
        for order in orders:
            turns.update(cls._plays_in_order(board, player, order))
        turns.discard(())
        if not turns:
            return ()

        max_moves = max(len(turn) for turn in turns)
        turns = {turn for turn in turns if len(turn) == max_moves}
        if max_moves == 1 and roll.first != roll.second:
            high = max(roll.first, roll.second)
            if any(turn[0].die == high for turn in turns):
                turns = {turn for turn in turns if turn[0].die == high}
        return tuple(sorted(turns, key=cls._turn_key))

    @classmethod
    def legal_moves(cls, board: Board, player: Player, roll: DiceRoll) -> tuple[Move, ...]:
        """Return unique legal first moves from all complete legal turn sequences."""
        return tuple(sorted(
            {turn[0] for turn in cls.legal_turns(board, player, roll) if turn},
            key=cls._move_key,
        ))

    @classmethod
    def is_legal_move(cls, board: Board, player: Player, roll: DiceRoll, move: Move) -> bool:
        """Check whether a move can begin a legal complete turn."""
        return move in cls.legal_moves(board, player, roll)

    @classmethod
    def _plays_in_order(cls, board: Board, player: Player, dice: tuple[int, ...]) -> set[Turn]:
        if not dice:
            return {()}
        die, rest = dice[0], dice[1:]
        moves = cls._single_die_moves(board, player, die)
        if not moves:
            return cls._plays_in_order(board, player, rest)

        plays: set[Turn] = set()
        for move in moves:
            next_board = board.apply_move(player, move.from_point, move.to_point)
            for tail in cls._plays_in_order(next_board, player, rest):
                plays.add((move, *tail))
        return plays

    @staticmethod
    def _single_die_moves(board: Board, player: Player, die: int) -> tuple[Move, ...]:
        moves: list[Move] = []
        if board.bar[player.index]:
            entry = 24 - die if player is Player.WHITE else die - 1
            if board.count_at(entry, player.opponent) < 2:
                moves.append(Move(BAR, entry, die))
            return tuple(moves)

        for source in range(24):
            if board.count_at(source, player) == 0:
                continue
            target = source - int(player) * die
            if 0 <= target < 24:
                if board.count_at(target, player.opponent) < 2:
                    moves.append(Move(source, target, die))
                continue

            if not board.all_in_home(player):
                continue
            distance_to_off = source + 1 if player is Player.WHITE else 24 - source
            if die == distance_to_off:
                moves.append(Move(source, OFF, die))
            elif die > distance_to_off:
                farther_points = range(source + 1, 6) if player is Player.WHITE else range(18, source)
                if not any(board.count_at(point, player) for point in farther_points):
                    moves.append(Move(source, OFF, die))
        return tuple(moves)

    @staticmethod
    def _move_key(move: Move) -> tuple[int, int, int]:
        return move.from_point, move.to_point, move.die

    @classmethod
    def _turn_key(cls, turn: Turn) -> tuple[tuple[int, int, int], ...]:
        return tuple(cls._move_key(move) for move in turn)
