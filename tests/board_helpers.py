"""Factories for valid custom positions in core tests."""

from backgammon.core.board import Board
from backgammon.core.player import Player


def position(
    white: dict[int, int] | None = None,
    black: dict[int, int] | None = None,
    white_bar: int = 0,
    black_bar: int = 0,
    white_off: int | None = None,
    black_off: int | None = None,
) -> Board:
    white = white or {}
    black = black or {}
    points = [0] * 24
    for point, count in white.items():
        points[point] += count
    for point, count in black.items():
        points[point] -= count
    if white_off is None:
        white_off = 15 - sum(white.values()) - white_bar
    if black_off is None:
        black_off = 15 - sum(black.values()) - black_bar
    return Board(tuple(points), (white_bar, black_bar), (white_off, black_off))


def player_counts(board: Board, player: Player) -> tuple[int, ...]:
    return tuple(board.count_at(point, player) for point in range(24))
