import json

import pytest

from backgammon.controllers.session_controller import GameMode, SessionController
from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.core.game_state import GameState
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from backgammon.storage.game_state_store import GameStateStore
from backgammon.storage.settings import SettingsStore, UserSettings


def test_game_state_round_trip_during_a_turn(tmp_path) -> None:
    state = GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(3, 5))
    state = GameEngine.apply_move(state, GameEngine.legal_moves(state)[0])
    save_path = tmp_path / "saves" / "position.json"

    GameStateStore.save(save_path, state)

    assert GameStateStore.load(save_path) == state


def test_interface_settings_round_trip_including_persian(tmp_path) -> None:
    settings_path = tmp_path / "settings.json"
    settings = UserSettings(language="fa", agent_speed="fast")

    SettingsStore.save(settings, settings_path)

    assert SettingsStore.load(settings_path) == settings
    assert "fa" in settings_path.read_text(encoding="utf-8")


def test_interface_settings_reject_invalid_values_and_ignore_corrupt_files(tmp_path) -> None:
    with pytest.raises(ValueError, match="language"):
        UserSettings(language="ar")
    with pytest.raises(ValueError, match="agent_speed"):
        UserSettings(agent_speed="instant")

    corrupt_path = tmp_path / "settings.json"
    corrupt_path.write_text("{", encoding="utf-8")
    assert SettingsStore.load(corrupt_path) == UserSettings()


def test_game_state_round_trip_before_a_roll_and_after_a_win(tmp_path) -> None:
    initial = GameEngine.new_game(first_player=Player.BLACK, match_target=7)
    initial_path = tmp_path / "initial.json"
    GameStateStore.save(initial_path, initial)
    assert GameStateStore.load(initial_path) == initial

    from tests.board_helpers import position
    from backgammon.core.move import OFF

    board = position(white={0: 1}, white_off=14, black_bar=15)
    state = GameEngine.roll_dice(GameEngine.new_game(board=board, match_target=3), DiceRoll(1, 2))
    last_move = next(move for move in GameEngine.legal_moves(state) if move.to_point == OFF)
    finished = GameEngine.apply_move(state, last_move)
    result_path = tmp_path / "result.json"
    GameStateStore.save(result_path, finished)
    assert GameStateStore.load(result_path) == finished


def test_game_state_store_rejects_unknown_schema(tmp_path) -> None:
    save_path = tmp_path / "future.json"
    save_path.write_text(json.dumps({"schema_version": 999, "state": {}}), encoding="utf-8")

    with pytest.raises(BackgammonError, match="schema version"):
        GameStateStore.load(save_path)


def test_game_state_store_rejects_corrupt_board_counts(tmp_path) -> None:
    save_path = tmp_path / "corrupt.json"
    payload = GameStateStore._encode(GameState.new_game())
    payload["state"]["points"][0] = "many"
    save_path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(BackgammonError, match="integer"):
        GameStateStore.load(save_path)


@pytest.mark.parametrize(
    "mode",
    [GameMode.HUMAN_VS_HUMAN, GameMode.HUMAN_VS_AGENT, GameMode.AGENT_VS_AGENT],
)
def test_session_save_load_preserves_mode_seats_and_state(tmp_path, mode) -> None:
    session = SessionController.create(mode, match_target=9, opening_roll=(6, 2))
    session.play(session.game.legal_moves[0])
    session.history.append("A White move was made.")
    session.pause()
    path = tmp_path / f"{mode.value}.json"

    session.save(path)
    restored = SessionController.load(path)

    assert restored.mode is mode
    assert restored.participants == session.participants
    assert restored.state == session.state
    assert restored.match.scores == session.match.scores
    assert restored.paused is True
    assert restored.game_number == 1
    assert restored.history == ["A White move was made."]


def test_session_load_rejects_invalid_mode_participant_mapping(tmp_path) -> None:
    path = tmp_path / "bad-session.json"
    session = SessionController.create(GameMode.HUMAN_VS_HUMAN)
    session.save(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["mode"] = GameMode.AGENT_VS_AGENT.value
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(BackgammonError, match="Participants do not match"):
        SessionController.load(path)


def test_session_persistence_preserves_agent_type_and_level(tmp_path) -> None:
    from backgammon.controllers.session_controller import Participant, ParticipantKind

    participants = (
        Participant("Random seat", ParticipantKind.AGENT, 1, "random"),
        Participant("Neural seat", ParticipantKind.AGENT, 5, "neural"),
    )
    session = SessionController.create(GameMode.AGENT_VS_AGENT, participants=participants)
    path = tmp_path / "agent-config.json"

    session.save(path)
    restored = SessionController.load(path)

    assert restored.participants == participants
