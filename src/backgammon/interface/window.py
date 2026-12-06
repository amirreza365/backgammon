"""Main Pygame-CE window and human-vs-human interaction loop."""

from __future__ import annotations

import random
import time
from pathlib import Path

import pygame

from backgammon.agents.agent_manager import AgentManager
from backgammon.agents.base_agent import AgentDecision, BaseAgent
from backgammon.controllers.session_controller import GameMode, SessionController
from backgammon.core.dice import DiceRoll
from backgammon.core.move import BAR, OFF, Move
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from backgammon.interface.animations import CheckerAnimation, DiceRollAnimation, SoundEffects
from backgammon.interface.board_renderer import BoardGeometry, BoardRenderer
from backgammon.interface.components.button import Button
from backgammon.interface.input_handler import InputHandler
from backgammon.interface.localization import localize_digits, make_font, player_name, render_text, tr
from backgammon.interface.menu import MainMenu
from backgammon.interface.theme import DEFAULT_THEME, Theme
from backgammon.storage.settings import SettingsStore, UserSettings
from backgammon.utils.config import runtime_data_path


class BackgammonWindow:
    """Desktop UI that delegates all state transitions to controllers."""

    SIZE = (1360, 820)
    BOARD_RECT = pygame.Rect(36, 104, 850, 590)
    SAVE_PATH = runtime_data_path("saves", "current_session.json")

    def __init__(
        self,
        *,
        theme: Theme = DEFAULT_THEME,
        create_display: bool = True,
    ) -> None:
        pygame.init()
        pygame.font.init()
        self.theme = theme
        self.create_display = create_display
        self.screen = pygame.display.set_mode(self.SIZE) if create_display else pygame.Surface(self.SIZE)
        if create_display:
            pygame.display.set_caption("Backgammon — Offline Play")
        self.clock = pygame.time.Clock()
        preferences = SettingsStore.load()
        self.menu = MainMenu(
            theme, language=preferences.language, agent_speed=preferences.agent_speed,
        )
        self.menu_screen = True
        self.session: SessionController | None = None
        self._agents: dict[Player, BaseAgent] = {}
        self._pending_agent_moves: list[Move] = []
        self._agent_due: float | None = None
        self.last_decision: AgentDecision | None = None
        self.input = InputHandler()
        self.board_renderer = BoardRenderer(theme)
        self.sound = SoundEffects()
        self.sound.set_enabled(self.menu.sound_enabled)
        self.dice_animation = DiceRollAnimation()
        self.checker_animation: CheckerAnimation | None = None
        self.history: list[str] = []
        self.status_message = tr("choose_match", self.menu.language)
        self.running = False
        self._menu_buttons: dict[str, Button] = {}
        self._game_buttons: dict[str, Button] = {}
        self._dice_rect = pygame.Rect(970, 235, 306, 56)
        self._off_rect = pygame.Rect(944, 485, 356, 42)

    def run(self) -> int:
        """Run the Pygame event loop until the user closes the window."""
        if not self.create_display:
            raise RuntimeError("run() needs a display; use draw_frame() for headless rendering.")
        self.running = True
        while self.running:
            now = time.perf_counter()
            for event in pygame.event.get():
                self._handle_event(event)
            self._update_animations(now)
            self.draw_frame(now)
            pygame.display.flip()
            self.clock.tick(60)
        pygame.quit()
        return 0

    def draw_frame(self, now: float | None = None) -> pygame.Surface:
        """Draw one frame; exposed for deterministic/headless render checks."""
        if self.menu_screen or self.session is None:
            self.menu.resume_enabled = self.SAVE_PATH.is_file()
            mouse = pygame.mouse.get_pos() if self.create_display else (0, 0)
            self._menu_buttons = self.menu.draw(self.screen, mouse)
        else:
            self._draw_game(time.perf_counter() if now is None else now)
        return self.screen

    def _handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.menu_screen:
                    self.running = False
                else:
                    self._return_to_menu()
            elif event.key in (pygame.K_SPACE, pygame.K_r) and not self.menu_screen:
                self._roll_dice()
            elif event.key == pygame.K_p and not self.menu_screen:
                self._toggle_pause()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.menu_screen:
                self._handle_menu_click(event.pos)
            else:
                if self.input.drag_position is None:
                    self._handle_game_click(event.pos)
        elif event.type == pygame.MOUSEMOTION and not self.menu_screen:
            self.input.move_drag(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and not self.menu_screen:
            self._handle_game_mouse_up(event.pos)

    def _handle_menu_click(self, position: tuple[int, int]) -> None:
        action = self.menu.click(position, self._menu_buttons)
        if action == "start":
            self._start_new_match()
        elif action == "resume":
            self._resume_saved_match()
        elif action == "sound":
            self.sound.set_enabled(self.menu.sound_enabled)
        elif action == "preferences":
            SettingsStore.save(UserSettings(self.menu.language, self.menu.agent_speed))

    def _handle_game_mouse_up(self, position: tuple[int, int]) -> None:
        """Drop a lifted checker on a legal point or keep the click selection."""
        if self.session is None or self.input.drag_position is None:
            return
        source = self.input.selected_source
        destination = self.input.point_at(position, self.geometry, self._off_rect)
        self.input.end_drag()
        if source is None or destination is None or destination == source:
            return
        move = self.input.resolve_destination(destination, self.session.game.legal_moves)
        if move is not None:
            self._play_move(move)
        else:
            self.status_message = tr("destination_illegal", self.menu.language)

    def _handle_game_click(self, position: tuple[int, int]) -> None:
        if self.session is None:
            return
        action = next((name for name, button in self._game_buttons.items() if button.contains(position)), None)
        if action == "roll":
            self._roll_dice()
            return
        if action == "pause":
            self._toggle_pause()
            return
        if action == "save":
            self._save_session()
            return
        if action == "menu":
            self._return_to_menu()
            return
        if action == "next_game":
            self._start_next_game()
            return
        if action == "restart":
            self._restart_match()
            return

        if self.session.paused or self.session.state.winner is not None:
            return
        if self._is_agent_turn():
            return
        state = self.session.state
        legal_moves = self.session.game.legal_moves
        die_rects = tuple(zip(
            self.board_renderer.dice_rects(self._dice_rect),
            (state.dice_roll.first, state.dice_roll.second) if state.dice_roll else (None, None),
        ))
        if state.dice_roll and self.input.click_die(position, die_rects):
            self.status_message = tr(
                "selected_die", self.menu.language, die=self.input.selected_die,
            )
            self.sound.play_click()
            return

        source_or_destination = self.input.point_at(position, self.geometry, self._off_rect)
        if source_or_destination is None:
            return
        if self.input.selected_source is None:
            if self.input.select_source(source_or_destination, legal_moves):
                self.input.begin_drag(position)
                self.status_message = tr("choose_destination", self.menu.language)
                self.sound.play_click()
            else:
                self.status_message = tr("checker_no_move", self.menu.language)
            return

        if source_or_destination == self.input.selected_source:
            self.input.reset()
            self.status_message = tr("selection_cleared", self.menu.language)
            return
        move = self.input.resolve_destination(source_or_destination, legal_moves)
        if move is not None:
            self._play_move(move)
            return
        if source_or_destination != OFF and any(
            move.from_point == source_or_destination for move in legal_moves
        ):
            self.input.select_source(source_or_destination, legal_moves)
            self.input.begin_drag(position)
            self.status_message = tr("selection_changed", self.menu.language)
            return

        self.status_message = tr("destination_illegal", self.menu.language)

    @property
    def geometry(self) -> BoardGeometry:
        return BoardGeometry(self.BOARD_RECT)

    @property
    def _speed_factor(self) -> float:
        """Time multiplier used by both animated checkers and inter-move waits."""
        return {"slow": 1.8, "normal": 1.0, "fast": 0.42}[self.menu.agent_speed]

    def _start_new_match(self) -> None:
        opening = self._opening_roll()
        try:
            self.session = SessionController.create(
                mode=self.menu.mode,
                match_target=self.menu.match_target,
                participants=self.menu.participants(),
                opening_roll=(opening.first, opening.second),
            )
            self._build_agents()
        except (BackgammonError, ValueError) as exc:
            self.status_message = str(exc)
            self.session = None
            return
        self.menu_screen = False
        self.input.reset()
        self.history = [tr("opening_roll", self.menu.language, white=opening.first, black=opening.second)]
        self.session.history = self.history
        self._pending_agent_moves.clear()
        self.last_decision = None
        self.status_message = tr("higher_opening", self.menu.language)
        self.dice_animation.start((opening.first, opening.second))
        self._schedule_agent_turn()

    def _resume_saved_match(self) -> None:
        try:
            self.session = SessionController.load(self.SAVE_PATH)
            self._build_agents()
            self.menu_screen = False
            self.input.reset()
            self.history = self.session.history
            self.history.append(tr("saved_restored", self.menu.language))
            if self.session.paused:
                self.session.resume()
            self.status_message = tr("saved_restored", self.menu.language)
            self._schedule_agent_turn()
        except BackgammonError as exc:
            self.status_message = str(exc)

    def _start_next_game(self) -> None:
        if self.session is None:
            return
        opening = self._opening_roll()
        try:
            self.session.next_game(opening_roll=(opening.first, opening.second))
            self.history = self.session.history
            self.history.append(tr(
                "game_opening", self.menu.language, game=self.session.game_number,
                first=opening.first, second=opening.second,
            ))
            self.input.reset()
            self._pending_agent_moves.clear()
            self.last_decision = None
            self.dice_animation.start((opening.first, opening.second))
            self.status_message = tr("new_game_started", self.menu.language)
            self._schedule_agent_turn()
        except BackgammonError as exc:
            self.status_message = str(exc)

    def _restart_match(self) -> None:
        if self.session is None:
            return
        current = self.session
        opening = self._opening_roll()
        try:
            self.session = SessionController.create(
                mode=current.mode,
                match_target=current.match.target,
                participants=current.participants,
                opening_roll=(opening.first, opening.second),
            )
            self._build_agents()
            self.history = [
                tr("match_restarted", self.menu.language),
                tr("opening_roll", self.menu.language, white=opening.first, black=opening.second),
            ]
            self.session.history = self.history
            self.input.reset()
            self._pending_agent_moves.clear()
            self.last_decision = None
            self.dice_animation.start((opening.first, opening.second))
            self.status_message = tr("match_restarted", self.menu.language)
            self._schedule_agent_turn()
        except (BackgammonError, ValueError) as exc:
            self.status_message = str(exc)

    def _build_agents(self) -> None:
        assert self.session is not None
        self._agents = {}
        for player in Player:
            participant = self.session.participants[player.index]
            if participant.kind.value == "agent":
                self._agents[player] = AgentManager.create_agent(
                    participant.agent_type or "heuristic",
                    participant.difficulty or 3,
                    seed=random.SystemRandom().randrange(0, 2**31),
                )

    def _is_agent_turn(self) -> bool:
        if self.session is None:
            return False
        participant = self.session.participants[self.session.state.player_on_roll.index]
        return participant.kind.value == "agent"

    def _schedule_agent_turn(self, delay: float = 0.35) -> None:
        delay *= self._speed_factor
        if (
            self.session is not None
            and not self.session.paused
            and self.session.state.winner is None
            and self.session.match.winner is None
            and self._is_agent_turn()
        ):
            self._agent_due = time.perf_counter() + delay
            participant = self.session.participants[self.session.state.player_on_roll.index]
            self.status_message = tr(
                "thinking", self.menu.language,
                name=player_name(participant.name, self.menu.language),
            )
        else:
            self._agent_due = None

    @staticmethod
    def _opening_roll() -> DiceRoll:
        roll = DiceRoll.roll()
        while roll.first == roll.second:
            roll = DiceRoll.roll()
        return roll

    def _roll_dice(self) -> None:
        if self.session is None or self.session.paused or self.session.state.winner is not None:
            return
        if self._is_agent_turn():
            self.status_message = tr("agent_turn", self.menu.language)
            return
        if self.session.state.dice_roll is not None:
            self.status_message = tr("dice_left", self.menu.language)
            return
        player = self.session.state.player_on_roll
        result = self.session.roll_dice()
        self.input.reset()
        if result.last_roll:
            self.dice_animation.start((result.last_roll.first, result.last_roll.second))
            self.history.append(tr(
                "roll_history", self.menu.language,
                name=player_name(player.name.title(), self.menu.language),
                first=result.last_roll.first, second=result.last_roll.second,
            ))
        if result.player_on_roll is not player:
            self.history.append(tr("no_legal_move", self.menu.language))
            self.status_message = tr("no_legal_move", self.menu.language)
            self._schedule_agent_turn()
        else:
            self.status_message = tr(
                "select_checker", self.menu.language,
                name=player_name(player.name.title(), self.menu.language),
            )

    def _play_move(self, move: Move, *, schedule_agent: bool = True) -> None:
        if self.session is None:
            return
        player = self.session.state.player_on_roll
        start = self._checker_center(move.from_point, player)
        end = self._checker_center(move.to_point, player)
        try:
            result = self.session.play(move)
        except BackgammonError as exc:
            self.status_message = str(exc)
            self.input.reset()
            return
        self.input.reset()
        self.sound.play_click()
        self.checker_animation = CheckerAnimation(
            player, start, end, time.perf_counter(), duration=0.22 * self._speed_factor,
        )
        notation = str(move)
        participant = self.session.participants[player.index]
        localized_name = player_name(participant.name, self.menu.language)
        self.history.append(f"{localized_name}: {localize_digits(notation, self.menu.language)}")
        self.status_message = (
            tr("wins_points", self.menu.language,
               name=player_name(result.winner.name.title(), self.menu.language),
               points=result.points_awarded)
            if result.winner else tr("played_move", self.menu.language, name=localized_name, move=notation)
        )
        if schedule_agent:
            self._schedule_agent_turn()

    def _advance_agent(self, now: float) -> None:
        """Perform one scheduled agent decision or one animated checker step."""
        if self.session is None or self.session.paused or not self._is_agent_turn():
            self._agent_due = None
            return

        if self._pending_agent_moves:
            move = self._pending_agent_moves.pop(0)
            self._play_move(move, schedule_agent=False)
            if self.session.state.winner is not None:
                self._pending_agent_moves.clear()
                self._agent_due = None
                return
            if self._pending_agent_moves:
                self._agent_due = now + 0.24 * self._speed_factor
            else:
                self._schedule_agent_turn(0.38)
            return

        player = self.session.state.player_on_roll
        agent = self._agents.get(player)
        if agent is None:
            self.status_message = tr(
                "agent_missing", self.menu.language,
                name=player_name(player.name.title(), self.menu.language),
            )
            self._agent_due = None
            return
        if self.session.state.dice_roll is None:
            rolled = self.session.roll_dice()
            if rolled.last_roll is not None:
                self.dice_animation.start((rolled.last_roll.first, rolled.last_roll.second))
                self.history.append(
                    tr(
                        "roll_history", self.menu.language,
                        name=player_name(self.session.participants[player.index].name, self.menu.language),
                        first=rolled.last_roll.first, second=rolled.last_roll.second,
                    )
                )
            if rolled.player_on_roll is not player:
                self.history.append(tr("agent_no_move", self.menu.language))
                self.status_message = tr("agent_no_move", self.menu.language)
                self._schedule_agent_turn(0.38)
                return

        decision = agent.choose_turn(self.session.state)
        self.last_decision = decision
        participant = self.session.participants[player.index]
        notation = "; ".join(str(move) for move in decision.moves)
        score = "n/a" if decision.evaluation_score is None else f"{decision.evaluation_score:.2f}"
        participant_name = player_name(participant.name, self.menu.language)
        self.history.append(tr(
            "agent_decision", self.menu.language,
            name=participant_name,
            moves=localize_digits(notation, self.menu.language),
            score=localize_digits(score, self.menu.language),
            count=decision.candidates_evaluated,
            ms=f"{decision.elapsed_ms:.1f}",
        ))
        self.status_message = (
            f"{participant_name} در حال اجرای حرکت انتخاب‌شده."
            if self.menu.language == "fa"
            else decision.explanation
        )
        self._pending_agent_moves = list(decision.moves)
        if self._pending_agent_moves:
            self._agent_due = now + 0.24 * self._speed_factor
        else:
            self._schedule_agent_turn(0.38)

    def _checker_center(self, point: int, player: Player) -> tuple[int, int]:
        geometry = self.geometry
        if point == BAR:
            return geometry.bar_rect.centerx, geometry.center_y + (-36 if player is Player.WHITE else 36)
        if point == OFF:
            return self._off_rect.centerx, self._off_rect.centery
        area = geometry.point_area(point)
        y = area.top + 24 if area.top < geometry.center_y else area.bottom - 24
        return area.centerx, y

    def _toggle_pause(self) -> None:
        if self.session is None:
            return
        if self.session.paused:
            try:
                self.session.resume()
                self.status_message = tr("game_resumed", self.menu.language)
                self._schedule_agent_turn(0.15)
            except BackgammonError as exc:
                self.status_message = str(exc)
        elif self.session.state.winner is None:
            self.session.pause()
            self._agent_due = None
            self.status_message = tr("game_paused", self.menu.language)

    def _save_session(self) -> None:
        if self.session is None:
            return
        try:
            self.session.save(self.SAVE_PATH)
            self.menu.resume_enabled = True
            self.status_message = tr("saved", self.menu.language)
        except BackgammonError as exc:
            self.status_message = str(exc)

    def _return_to_menu(self) -> None:
        if self.session is not None:
            self._save_session()
        self._agent_due = None
        self._pending_agent_moves.clear()
        self.menu_screen = True
        self.input.reset()

    def _update_animations(self, now: float) -> None:
        if self.checker_animation and self.checker_animation.position(now) is None:
            self.checker_animation = None
        if self._agent_due is not None and now >= self._agent_due:
            self._agent_due = None
            self._advance_agent(now)

    def _draw_game(self, now: float) -> None:
        assert self.session is not None
        self.screen.fill(self.theme.background)
        mouse = pygame.mouse.get_pos() if self.create_display else (0, 0)
        self._draw_header()
        state = self.session.state
        selected_die = self.input.selected_die
        legal_moves = (
            self.session.game.legal_moves
            if not self.session.paused and not self._is_agent_turn()
            else ()
        )
        self.board_renderer.draw(
            self.screen,
            state.board,
            self.geometry,
            legal_moves=legal_moves,
            selected_source=self.input.selected_source,
            selected_die=selected_die,
            animated_checker=(
                (self.checker_animation.player, position)
                if self.checker_animation and (position := self.checker_animation.position(now)) is not None
                else None
            ),
            dragged_checker=(
                (state.player_on_roll, self.input.selected_source, self.input.drag_position)
                if self.input.drag_position is not None and self.input.selected_source is not None
                else None
            ),
            language=self.menu.language,
        )
        self._draw_sidebar(mouse, now)
        if self.session.paused:
            self._draw_pause_overlay()

    def _draw_header(self) -> None:
        title = render_text(
            make_font(34, self.menu.language), tr("title", self.menu.language),
            True, self.theme.text, self.menu.language,
        )
        self.screen.blit(title, (38, 28))
        assert self.session is not None
        mode_key = {
            GameMode.HUMAN_VS_HUMAN: "human_human",
            GameMode.HUMAN_VS_AGENT: "human_agent",
            GameMode.AGENT_VS_AGENT: "agent_agent",
        }[self.session.mode]
        tag = render_text(
            make_font(24, self.menu.language),
            tr(
                "roll_tag", self.menu.language,
                mode=tr(mode_key, self.menu.language), offline=tr("offline", self.menu.language),
            ),
            True, self.theme.muted, self.menu.language,
        )
        if self.menu.language == "fa":
            self.screen.blit(tag, tag.get_rect(topright=(1322, 34)))
        else:
            self.screen.blit(tag, (250, 34))

    def _blit_sidebar_text(
        self,
        text: str,
        font: pygame.font.Font,
        color: tuple[int, int, int],
        y: int,
        *,
        max_width: int = 360,
    ) -> None:
        """Fit a line to the sidebar and anchor Persian labels on its right edge."""
        rendered = render_text(font, text, True, color, self.menu.language)
        if rendered.get_width() > max_width:
            height = max(1, round(rendered.get_height() * max_width / rendered.get_width()))
            rendered = pygame.transform.smoothscale(rendered, (max_width, height))
        if self.menu.language == "fa":
            self.screen.blit(rendered, rendered.get_rect(topright=(1304, y)))
        else:
            self.screen.blit(rendered, (944, y))

    def _draw_sidebar(self, mouse: tuple[int, int], now: float) -> None:
        assert self.session is not None
        session = self.session
        state = session.state
        panel = pygame.Rect(918, 90, 410, 690)
        pygame.draw.rect(self.screen, self.theme.panel, panel, border_radius=18)
        font = make_font(27, self.menu.language)
        small = make_font(22, self.menu.language)
        title = tr(
            "match_game" if session.match.target is not None else "game_only",
            self.menu.language, target=session.match.target, game=session.game_number,
        )
        self._blit_sidebar_text(title, font, self.theme.text, 112)

        white_name = player_name(session.participants[Player.WHITE.index].name, self.menu.language)
        black_name = player_name(session.participants[Player.BLACK.index].name, self.menu.language)
        score_line = render_text(
            small,
            tr(
                "score_line", self.menu.language,
                white=white_name, white_score=session.match.scores[0],
                black=black_name, black_score=session.match.scores[1],
            ), True, self.theme.checker_light, self.menu.language,
        )
        if self.menu.language == "fa":
            self.screen.blit(score_line, score_line.get_rect(topright=(1304, 158)))
        else:
            self.screen.blit(score_line, (944, 158))

        player_text = (
            tr("match_wins", self.menu.language) if session.match.winner else
            tr("wins", self.menu.language, name=player_name(state.winner.name.title(), self.menu.language))
            if state.winner else
            tr("to_move", self.menu.language, name=player_name(
                session.participants[state.player_on_roll.index].name, self.menu.language,
            ))
        )
        player_font = make_font(38, self.menu.language)
        player_surface = render_text(
            player_font, player_text, True, self.theme.accent, self.menu.language,
        )
        if self.menu.language == "fa":
            self.screen.blit(player_surface, player_surface.get_rect(topright=(1304, 194)))
        else:
            self.screen.blit(player_surface, (944, 194))

        values = self.dice_animation.values(now) if self.dice_animation.active else None
        if values is None:
            roll = state.dice_roll or state.last_roll
            values = (roll.first, roll.second) if roll else (None, None)
        remaining = tuple(sorted({option[0].die for option in state.turn_options if option}))
        self.board_renderer.draw_dice(
            self.screen,
            values[0],
            values[1],
            self._dice_rect,
            remaining=remaining,
            language=self.menu.language,
        )

        buttons = self._layout_game_buttons(state.winner is None and session.match.winner is None)
        for button in buttons.values():
            button.draw(self.screen, small, mouse, theme=self.theme, language=self.menu.language)
        self._game_buttons = buttons
        self._off_rect = buttons["bear_off"].rect

        bar_label_text = tr(
            "bar_off", self.menu.language,
            white_bar=state.board.bar[0], black_bar=state.board.bar[1],
            white_off=state.board.off[0], black_off=state.board.off[1],
        )
        self._blit_sidebar_text(
            bar_label_text, small, self.theme.muted, 538, max_width=356,
        )
        message_font = make_font(20 if self.menu.language == "fa" else 22, self.menu.language)
        self._blit_sidebar_text(
            self.status_message, message_font, self.theme.text, 566,
        )
        heading_y = 602
        if self.last_decision is not None:
            score = "n/a" if self.last_decision.evaluation_score is None else f"{self.last_decision.evaluation_score:.2f}"
            analysis = tr(
                "agent_analysis", self.menu.language,
                score=score, count=self.last_decision.candidates_evaluated,
                ms=f"{self.last_decision.elapsed_ms:.1f}",
            )
            self._blit_sidebar_text(analysis, small, self.theme.success, 588)
            heading_y = 615
        self._blit_sidebar_text(tr("history", self.menu.language), small, self.theme.accent, heading_y)
        for index, item in enumerate(self.history[-7:]):
            self._blit_sidebar_text(
                item, make_font(18 if self.menu.language == "fa" else 20, self.menu.language),
                self.theme.muted, heading_y + 28 + index * 18,
            )

    def _layout_game_buttons(self, can_play: bool) -> dict[str, Button]:
        assert self.session is not None
        state = self.session.state
        has_roll = state.dice_roll is not None
        finished = state.winner is not None
        match_finished = self.session.match.winner is not None
        is_agent = self._is_agent_turn()
        buttons = {
            "roll": Button(pygame.Rect(944, 319, 166, 48), tr("roll", self.menu.language), can_play and not is_agent and not has_roll and not self.session.paused),
            "pause": Button(pygame.Rect(1120, 319, 180, 48), tr("resume_game" if self.session.paused else "pause", self.menu.language), not match_finished),
            "save": Button(pygame.Rect(944, 378, 166, 42), tr("save", self.menu.language)),
            "menu": Button(pygame.Rect(1120, 378, 180, 42), tr("main_menu", self.menu.language)),
            "next_game": Button(
                pygame.Rect(944, 432, 356, 42),
                tr("next_game", self.menu.language) if not match_finished else tr("match_complete", self.menu.language),
                finished and not match_finished,
            ),
            "bear_off": Button(
                pygame.Rect(944, 485, 176, 42), tr("bear_off", self.menu.language),
                can_play and not is_agent and not self.session.paused and self.input.selected_source is not None
                and any(move.to_point == OFF and move.from_point == self.input.selected_source
                        and (self.input.selected_die is None or move.die == self.input.selected_die)
                        for move in self.session.game.legal_moves),
            ),
            "restart": Button(pygame.Rect(1128, 485, 172, 42), tr("restart_match", self.menu.language)),
        }
        if self.menu.language == "fa":
            panel_left, panel_right = 918, 1328
            for button in buttons.values():
                button.rect.x = panel_left + panel_right - button.rect.right
        return buttons

    def _draw_pause_overlay(self) -> None:
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        text = render_text(
            make_font(64, self.menu.language), tr("paused", self.menu.language),
            True, self.theme.text, self.menu.language,
        )
        self.screen.blit(text, text.get_rect(center=(self.screen.get_width() // 2, self.screen.get_height() // 2)))
