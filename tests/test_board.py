import pytest

from backgammon.core.board import Board
from backgammon.core.move import BAR
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from tests.board_helpers import position


def test_standard_board_has_fifteen_checkers_per_player() -> None:
    board = Board.standard()

    assert board.checker_count(Player.WHITE) == 15
    assert board.checker_count(Player.BLACK) == 15
    assert board.count_at(23, Player.WHITE) == 2
    assert board.count_at(0, Player.BLACK) == 2


def test_move_hits_blot_and_moves_opponent_to_bar() -> None:
    board = position(white={10: 1}, black={8: 1})

    result = board.apply_move(Player.WHITE, 10, 8)

    assert result.count_at(8, Player.WHITE) == 1
    assert result.count_at(8, Player.BLACK) == 0
    assert result.bar[Player.BLACK.index] == 1
    assert result.checker_count(Player.WHITE) == 15
    assert result.checker_count(Player.BLACK) == 15


def test_move_rejects_empty_source() -> None:
    with pytest.raises(BackgammonError, match="no checker"):
        Board.standard().apply_move(Player.WHITE, 0, 1)


def test_board_rejects_non_conserving_positions() -> None:
    with pytest.raises(ValueError, match="exactly 15"):
        Board((0,) * 24)


def test_bar_constant_is_not_a_board_point() -> None:
    assert BAR == -1
