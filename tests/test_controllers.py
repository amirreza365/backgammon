import pytest

from backgammon.controllers.session_controller import (
    GameMode,
    Participant,
    ParticipantKind,
    SessionController,
)
from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.core.move import OFF
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from tests.board_helpers import position


@pytest.mark.parametrize(
    "mode,expected_kinds",
    [
        (GameMode.HUMAN_VS_HUMAN, (ParticipantKind.HUMAN, ParticipantKind.HUMAN)),
        (GameMode.HUMAN_VS_AGENT, (ParticipantKind.HUMAN, ParticipantKind.AGENT)),
        (GameMode.AGENT_VS_AGENT, (ParticipantKind.AGENT, ParticipantKind.AGENT)),
    ],
)
def test_session_creates_each_supported_mode(mode, expected_kinds) -> None:
    session = SessionController.create(mode)

    assert tuple(person.kind for person in session.participants) == expected_kinds
    assert session.state.match_target is None


def test_session_opening_roll_and_game_controller_share_state() -> None:
    session = SessionController.create(GameMode.HUMAN_VS_AGENT, opening_roll=(2, 6))

    assert session.state.player_on_roll is Player.BLACK
    assert session.state.dice_roll == DiceRoll(2, 6)
    before = session.state.board
    move = session.game.legal_moves[0]
    result = session.play(move)
    assert result.board != before
    assert result == session.state


def test_pause_prevents_moves_and_resume_restores_play() -> None:
    session = SessionController.create()
    session.roll_dice(DiceRoll(1, 2))
    session.pause()

    with pytest.raises(BackgammonError, match="paused"):
        session.play(session.game.legal_moves[0])
    with pytest.raises(BackgammonError, match="paused"):
        session.roll_dice(DiceRoll(3, 4))

    session.resume()
    assert session.play(session.game.legal_moves[0])


def test_completed_game_updates_match_and_next_game_uses_score() -> None:
    session = SessionController.create(match_target=3)
    board = position(white={0: 1}, white_off=14, black_bar=15)
    ready_to_bear_off = GameEngine.roll_dice(
        GameEngine.new_game(match_target=3, board=board), DiceRoll(1, 2)
    )
    session.game.replace_state(ready_to_bear_off)
    move = next(move for move in session.game.legal_moves if move.from_point == 0 and move.to_point == OFF)

    result = session.play(move)

    assert result.winner is Player.WHITE
    assert session.match.scores == (3, 0)
    assert session.match.games_played == 1
    assert session.match.winner is Player.WHITE
    with pytest.raises(BackgammonError, match="already over"):
        session.next_game()


def test_nonterminal_match_can_start_next_game_with_accumulated_score() -> None:
    session = SessionController.create(match_target=5)
    board = position(white={0: 1}, white_off=14, black={23: 1}, black_off=14)
    state = GameEngine.roll_dice(
        GameEngine.new_game(match_target=5, board=board), DiceRoll(1, 2)
    )
    session.game.replace_state(state)
    move = next(move for move in session.game.legal_moves if move.from_point == 0 and move.to_point == OFF)
    session.play(move)

    next_state = session.next_game(first_player=Player.BLACK)

    assert next_state.player_on_roll is Player.BLACK
    assert next_state.scores == (1, 0)
    assert session.game_number == 2


def test_participant_mode_mismatch_is_rejected() -> None:
    participants = (
        Participant("One", ParticipantKind.AGENT, difficulty=2),
        Participant("Two", ParticipantKind.HUMAN),
    )
    with pytest.raises(ValueError, match="do not match"):
        SessionController.create(GameMode.HUMAN_VS_AGENT, participants=participants)
