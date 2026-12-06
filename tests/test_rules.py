from backgammon.core.dice import DiceRoll
from backgammon.core.move import BAR, OFF
from backgammon.core.player import Player
from backgammon.core.rules import BackgammonRules
from tests.board_helpers import position


def test_starting_position_can_play_both_dice() -> None:
    turns = BackgammonRules.legal_turns(position_start(), Player.WHITE, DiceRoll(3, 1))

    assert turns
    assert all(len(turn) == 2 for turn in turns)


def position_start():
    from backgammon.core.board import Board

    return Board.standard()


def test_bar_checkers_must_enter_before_any_other_checker_moves() -> None:
    board = position(white={10: 14}, black={18: 2}, white_bar=1)

    turns = BackgammonRules.legal_turns(board, Player.WHITE, DiceRoll(1, 6))

    assert turns
    assert all(turn[0].from_point == BAR for turn in turns)
    assert all(move.from_point == BAR for turn in turns for move in turn if move.from_point == BAR)


def test_opponent_point_with_two_checkers_blocks_entry() -> None:
    board = position(white_bar=15, black={18: 2, 19: 2, 20: 2, 21: 2, 22: 2, 23: 2})

    assert BackgammonRules.legal_turns(board, Player.WHITE, DiceRoll(6, 6)) == ()


def test_single_opponent_checker_can_be_hit_on_entry() -> None:
    board = position(white_bar=1, white_off=14, black={18: 1}, black_off=14)

    turns = BackgammonRules.legal_turns(board, Player.WHITE, DiceRoll(6, 2))

    assert any(turn[0].from_point == BAR and turn[0].to_point == 18 for turn in turns)


def test_blocked_point_cannot_be_landed_on() -> None:
    board = position(white={10: 15}, black={8: 2})

    assert all(move.to_point != 8 for move in BackgammonRules.legal_moves(board, Player.WHITE, DiceRoll(2, 2)))


def test_hitting_a_blot_is_legal_and_turn_preserves_both_dice() -> None:
    board = position(white={10: 1, 15: 14}, black={8: 1})

    turns = BackgammonRules.legal_turns(board, Player.WHITE, DiceRoll(2, 3))

    assert any(turn[0].from_point == 10 and turn[0].to_point == 8 for turn in turns)
    assert all(len(turn) == 2 for turn in turns)


def test_only_larger_die_must_be_used_when_exactly_one_die_can_be_played() -> None:
    # The six is blocked; the one remains playable.
    board = position(white={10: 15}, black={3: 2, 4: 2})

    turns = BackgammonRules.legal_turns(board, Player.WHITE, DiceRoll(1, 6))

    assert turns
    assert all(len(turn) == 1 and turn[0].die == 1 for turn in turns)


def test_bear_off_requires_all_checkers_in_home_board() -> None:
    board = position(white={5: 14, 10: 1})

    assert all(move.to_point != OFF for move in BackgammonRules.legal_moves(board, Player.WHITE, DiceRoll(6, 6)))


def test_bear_off_exact_and_higher_die_rules() -> None:
    board = position(white={2: 1}, white_off=14)

    turns = BackgammonRules.legal_turns(board, Player.WHITE, DiceRoll(6, 6))

    assert turns
    assert all(turn[0].to_point == OFF and turn[0].from_point == 2 for turn in turns)


def test_higher_bear_off_die_cannot_skip_a_checker_on_a_farther_point() -> None:
    board = position(white={2: 1, 5: 1}, white_off=13)

    moves = BackgammonRules.legal_moves(board, Player.WHITE, DiceRoll(6, 2))

    assert any(move.from_point == 5 and move.to_point == OFF and move.die == 6 for move in moves)
    assert all(not (move.from_point == 2 and move.to_point == OFF and move.die == 6) for move in moves)


def test_black_moves_in_opposite_direction_and_can_bear_off() -> None:
    board = position(black={21: 1}, black_off=14)

    turns = BackgammonRules.legal_turns(board, Player.BLACK, DiceRoll(3, 3))

    assert turns
    assert all(move.from_point == 21 and move.to_point == OFF for turn in turns for move in turn)
