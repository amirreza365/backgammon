import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.core.move import BAR, OFF
from backgammon.core.player import Player
from backgammon.controllers.session_controller import (
    GameMode,
    Participant,
    ParticipantKind,
    SessionController,
)
from backgammon.interface.board_renderer import BoardGeometry, BoardRenderer
from backgammon.interface.input_handler import InputHandler
from backgammon.interface.localization import make_font, tr
from backgammon.interface.menu import MainMenu
from backgammon.interface.window import BackgammonWindow
from backgammon.storage.settings import SettingsStore, UserSettings


def test_board_geometry_maps_every_point_to_a_unique_clickable_area() -> None:
    geometry = BoardGeometry(pygame.Rect(36, 104, 850, 590))
    centers = []

    for point in range(24):
        center = geometry.point_area(point).center
        centers.append(center)
        assert geometry.point_at(center) == point

    assert len(set(centers)) == 24
    assert geometry.point_at(geometry.bar_rect.center) is None


def test_mouse_handler_resolves_only_a_legal_source_destination_pair() -> None:
    pygame.init()
    try:
        state = GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(1, 2))
        legal = GameEngine.legal_moves(state)
        move = legal[0]
        handler = InputHandler()

        assert handler.select_source(move.from_point, legal)
        assert handler.resolve_destination(move.to_point, legal) in legal
        assert not handler.select_source(24, legal)
    finally:
        pygame.quit()


def test_main_menu_exposes_start_target_sound_and_resume_controls() -> None:
    pygame.init()
    try:
        surface = pygame.Surface((1360, 820))
        menu = MainMenu()
        menu.resume_enabled = True
        buttons = menu.draw(surface, (0, 0))

        assert buttons["start"].enabled
        assert buttons["resume"].enabled
        assert menu.match_target == 5
        assert menu.click(buttons["target_plus"].rect.center, buttons) == "changed"
        assert menu.match_target == 7
        assert menu.click(buttons["sound"].rect.center, buttons) == "sound"
        assert menu.sound_enabled is False
    finally:
        pygame.quit()


def test_menu_configures_each_agent_seat_and_difficulty() -> None:
    pygame.init()
    try:
        menu = MainMenu()
        surface = pygame.Surface((1360, 820))
        buttons = menu.draw(surface, (0, 0))
        menu.click(buttons["mode_next"].rect.center, buttons)
        buttons = menu.draw(surface, (0, 0))
        menu.click(buttons["black_type_next"].rect.center, buttons)
        menu.click(buttons["black_level_next"].rect.center, buttons)
        buttons = menu.draw(surface, (0, 0))
        menu.click(buttons["mode_next"].rect.center, buttons)

        white, black = menu.participants()

        assert menu.mode is GameMode.AGENT_VS_AGENT
        assert white.kind is ParticipantKind.AGENT
        assert white.agent_type == "heuristic"
        assert black.kind is ParticipantKind.AGENT
        assert black.agent_type == "neural"
        assert black.difficulty == 4
    finally:
        pygame.quit()


def test_menu_selects_persian_and_agent_animation_speed() -> None:
    pygame.init()
    try:
        menu = MainMenu()
        surface = pygame.Surface((1360, 820))
        buttons = menu.draw(surface, (0, 0))
        assert menu.click(buttons["language_next"].rect.center, buttons) == "preferences"
        assert menu.language == "fa"
        assert tr("start", menu.language) == "شروع مسابقهٔ جدید"
        assert make_font(22, "fa").size("تخته‌نرد")[0] > 0

        buttons = menu.draw(surface, (0, 0))
        assert not buttons["speed_next"].enabled
        menu.click(buttons["mode_next"].rect.center, buttons)
        buttons = menu.draw(surface, (0, 0))
        assert buttons["speed_next"].enabled
        assert menu.click(buttons["speed_next"].rect.center, buttons) == "preferences"
        assert menu.agent_speed == "fast"
    finally:
        pygame.quit()


def test_window_restores_saved_language_and_agent_speed(monkeypatch, tmp_path) -> None:
    settings_path = tmp_path / "settings.json"
    SettingsStore.save(UserSettings(language="fa", agent_speed="slow"), settings_path)
    monkeypatch.setattr(SettingsStore, "DEFAULT_PATH", settings_path)

    window = BackgammonWindow(create_display=False)

    assert window.menu.language == "fa"
    assert window.menu.agent_speed == "slow"
    pygame.quit()


def test_mouse_drag_lifts_and_moves_a_legal_checker() -> None:
    window = BackgammonWindow(create_display=False)
    try:
        window.session = SessionController.create(
            GameMode.HUMAN_VS_HUMAN,
            opening_roll=(6, 1),
        )
        window.menu_screen = False
        window.draw_frame()
        before = window.session.state.board
        move = window.session.game.legal_moves[0]
        source = window.geometry.point_area(move.from_point).center
        destination = window.geometry.point_area(move.to_point).center

        window._handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=source))
        assert window.input.drag_position == source
        window._handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=destination, rel=(0, 0), buttons=(1, 0, 0)))
        window._handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=destination))

        assert window.session.state.board != before
        assert window.input.drag_position is None
    finally:
        pygame.quit()


def test_agent_speed_scales_checker_animation_and_schedule_delay() -> None:
    window = BackgammonWindow(create_display=False)
    window.menu.agent_speed = "slow"
    assert window._speed_factor == 1.8
    window.menu.agent_speed = "fast"
    assert window._speed_factor == 0.42
    pygame.quit()


def test_board_renderer_draws_standard_position_without_a_window() -> None:
    pygame.init()
    try:
        surface = pygame.Surface((1360, 820))
        renderer = BoardRenderer()
        geometry = BoardGeometry(pygame.Rect(36, 104, 850, 590))

        renderer.draw(surface, GameEngine.new_game().board, geometry)

        assert surface.get_at((40, 350))[:3] != (0, 0, 0)
        assert renderer.dice_rects(pygame.Rect(970, 235, 306, 56))[0].width > 0
    finally:
        pygame.quit()


def test_window_can_start_and_render_a_match_headlessly() -> None:
    window = BackgammonWindow(create_display=False)
    try:
        window.draw_frame()
        window._handle_menu_click(window._menu_buttons["start"].rect.center)

        assert window.session is not None
        assert window.session.state.dice_roll is not None
        frame = window.draw_frame()
        assert frame.get_size() == window.SIZE
    finally:
        pygame.quit()


def test_mouse_clicks_play_a_move_through_the_session_controller() -> None:
    window = BackgammonWindow(create_display=False)
    try:
        window.draw_frame()
        window._handle_menu_click(window._menu_buttons["start"].rect.center)
        before = window.session.state.board
        player = window.session.state.player_on_roll
        move = window.session.game.legal_moves[0]
        source = (
            window.geometry.bar_rect.center
            if move.from_point == BAR
            else window.geometry.point_area(move.from_point).center
        )
        destination = (
            window._off_rect.center
            if move.to_point == OFF
            else window.geometry.point_area(move.to_point).center
        )

        window._handle_game_click(source)
        window._handle_game_click(destination)

        assert window.session.state.board != before
        assert window.history[-1].startswith(f"{player.name.title()}:")
    finally:
        pygame.quit()


def test_pygame_event_loop_starts_and_shuts_down_cleanly() -> None:
    window = BackgammonWindow(create_display=True)
    pygame.event.post(pygame.event.Event(pygame.QUIT))

    assert window.run() == 0


def test_human_vs_agent_window_automatically_plays_agent_turn() -> None:
    window = BackgammonWindow(create_display=False)
    participants = (
        Participant("Human", ParticipantKind.HUMAN),
        Participant("Black Random", ParticipantKind.AGENT, 2, "random"),
    )
    window.session = SessionController.create(
        GameMode.HUMAN_VS_AGENT,
        participants=participants,
        opening_roll=(1, 6),
    )
    window.menu_screen = False
    window.history = window.session.history
    window._build_agents()
    now = pygame.time.get_ticks() / 1000

    window._advance_agent(now)
    for step in range(5):
        if not window._pending_agent_moves:
            break
        window._advance_agent(now + step + 1)

    assert window.last_decision is not None
    assert window.last_decision.player is Player.BLACK
    assert window.session.state.player_on_roll is Player.WHITE
    assert window.session.state.dice_roll is None
    assert any("Black Random:" in entry for entry in window.history)
    pygame.quit()


def test_neural_agent_exposes_analysis_through_the_game_window() -> None:
    window = BackgammonWindow(create_display=False)
    participants = (
        Participant("Human", ParticipantKind.HUMAN),
        Participant("Neural Black", ParticipantKind.AGENT, 5, "neural"),
    )
    window.session = SessionController.create(
        GameMode.HUMAN_VS_AGENT,
        participants=participants,
        opening_roll=(1, 6),
    )
    window.menu_screen = False
    window.history = window.session.history
    window._build_agents()

    window._advance_agent(20.0)
    window.draw_frame(20.0)

    assert window.last_decision is not None
    assert window.last_decision.evaluation_score is not None
    assert window.last_decision.win_probability is None
    assert window._pending_agent_moves
    pygame.quit()


def test_agent_vs_agent_can_pause_and_resume_without_advancing() -> None:
    window = BackgammonWindow(create_display=False)
    participants = (
        Participant("White Bot", ParticipantKind.AGENT, 3, "random"),
        Participant("Black Bot", ParticipantKind.AGENT, 3, "random"),
    )
    window.session = SessionController.create(
        GameMode.AGENT_VS_AGENT,
        participants=participants,
        opening_roll=(1, 6),
    )
    window._build_agents()
    before = window.session.state

    window.session.pause()
    window._advance_agent(1_000_000.0)
    assert window.session.state == before

    window.session.resume()
    window._advance_agent(1_000_000.0)
    assert window.last_decision is not None
    assert window.last_decision.player is Player.BLACK
    pygame.quit()


def test_agent_vs_agent_automatically_alternates_both_seats() -> None:
    window = BackgammonWindow(create_display=False)
    participants = (
        Participant("White Bot", ParticipantKind.AGENT, 3, "random"),
        Participant("Black Bot", ParticipantKind.AGENT, 3, "random"),
    )
    window.session = SessionController.create(
        GameMode.AGENT_VS_AGENT,
        participants=participants,
        opening_roll=(1, 6),
    )
    window.history = window.session.history
    window._build_agents()
    now = 10.0

    for turn in range(2):
        window._advance_agent(now + turn * 10)
        for move_step in range(5):
            if not window._pending_agent_moves:
                break
            window._advance_agent(now + turn * 10 + move_step + 1)

    assert window.session.state.player_on_roll is Player.BLACK
    assert any("Black Bot:" in entry for entry in window.history)
    assert any("White Bot:" in entry for entry in window.history)
    pygame.quit()


def test_restart_match_resets_score_and_keeps_selected_agents() -> None:
    window = BackgammonWindow(create_display=False)
    participants = (
        Participant("White Bot", ParticipantKind.AGENT, 2, "random"),
        Participant("Black Bot", ParticipantKind.AGENT, 4, "neural"),
    )
    window.session = SessionController.create(
        GameMode.AGENT_VS_AGENT,
        match_target=5,
        participants=participants,
        opening_roll=(1, 6),
    )
    window._build_agents()
    window.session.match.scores = (3, 2)

    window._restart_match()

    assert window.session.mode is GameMode.AGENT_VS_AGENT
    assert window.session.match.target == 5
    assert window.session.match.scores == (0, 0)
    assert window.session.participants == participants
    assert set(window._agents) == {Player.WHITE, Player.BLACK}
    assert window.session.state.dice_roll is not None
    pygame.quit()
