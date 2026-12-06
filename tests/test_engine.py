import pytest

from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.core.move import Move, OFF
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from tests.board_helpers import position


def test_roll_and_move_advances_turn_after_all_dice_are_used() -> None:
    state = GameEngine.new_game()
    rolled = GameEngine.roll_dice(state, DiceRoll(1, 2))

    assert rolled.player_on_roll is Player.WHITE
    assert rolled.dice_roll == DiceRoll(1, 2)
    while rolled.dice_roll is not None:
        rolled = GameEngine.apply_move(rolled, GameEngine.legal_moves(rolled)[0])

    assert rolled.player_on_roll is Player.BLACK
    assert rolled.dice_roll is None


def test_cannot_roll_twice_or_make_an_illegal_move() -> None:
    rolled = GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(1, 2))

    with pytest.raises(BackgammonError, match="not been fully played"):
        GameEngine.roll_dice(rolled, DiceRoll(3, 4))
    with pytest.raises(BackgammonError, match="not legal"):
        GameEngine.apply_move(rolled, Move(0, 1, 6))


def test_opening_roll_selects_higher_die_player_and_uses_both_values() -> None:
    state = GameEngine.start_with_opening_roll(3, 5)

    assert state.player_on_roll is Player.BLACK
    assert state.dice_roll == DiceRoll(3, 5)
    assert GameEngine.legal_moves(state)


def test_tied_opening_dice_must_be_rolled_again() -> None:
    with pytest.raises(BackgammonError, match="tied"):
        GameEngine.start_with_opening_roll(4, 4)


def test_no_legal_entry_automatically_passes_the_turn() -> None:
    board = position(
        white_bar=15,
        black={18: 2, 19: 2, 20: 2, 21: 2, 22: 2, 23: 2},
    )
    rolled = GameEngine.roll_dice(GameEngine.new_game(board=board), DiceRoll(6, 6))

    assert rolled.player_on_roll is Player.BLACK
    assert rolled.dice_roll is None
    assert rolled.last_roll == DiceRoll(6, 6)


def test_single_game_win_awards_one_match_point() -> None:
    board = position(white={0: 1}, black={23: 1}, white_off=14, black_off=14)
    state = GameEngine.roll_dice(GameEngine.new_game(board=board, match_target=5), DiceRoll(1, 2))
    move = next(move for move in GameEngine.legal_moves(state) if move.from_point == 0 and move.to_point == OFF)

    result = GameEngine.apply_move(state, move)

    assert result.winner is Player.WHITE
    assert result.points_awarded == 1
    assert result.scores == (1, 0)
    assert result.match_winner is None


def test_gammon_awards_two_match_points() -> None:
    board = position(white={0: 1}, white_off=14, black={23: 15}, black_off=0)
    state = GameEngine.roll_dice(GameEngine.new_game(board=board, match_target=5), DiceRoll(1, 2))
    move = next(move for move in GameEngine.legal_moves(state) if move.from_point == 0 and move.to_point == OFF)

    result = GameEngine.apply_move(state, move)

    assert result.points_awarded == 2
    assert result.scores == (2, 0)


def test_backgammon_awards_three_and_can_win_the_match() -> None:
    board = position(white={0: 1}, white_off=14, black_bar=15, black_off=0)
    state = GameEngine.roll_dice(GameEngine.new_game(board=board, match_target=3, scores=(0, 0)), DiceRoll(1, 2))
    move = next(move for move in GameEngine.legal_moves(state) if move.from_point == 0 and move.to_point == OFF)

    result = GameEngine.apply_move(state, move)

    assert result.points_awarded == 3
    assert result.scores == (3, 0)
    assert result.match_winner is Player.WHITE
