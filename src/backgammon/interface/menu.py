"""Main menu with game-mode, match-length, and agent configuration."""

from __future__ import annotations

import pygame

from backgammon.controllers.session_controller import GameMode, Participant, ParticipantKind
from backgammon.interface.components.button import Button
from backgammon.interface.localization import make_font, render_text, tr
from backgammon.interface.theme import DEFAULT_THEME, Theme


class MainMenu:
    """Draw the main menu and expose a validated seat configuration."""

    TARGETS = (1, 3, 5, 7)
    AGENT_TYPES = ("random", "heuristic", "neural")
    LANGUAGES = ("en", "fa")
    AGENT_SPEEDS = ("slow", "normal", "fast")
    MODES = (
        GameMode.HUMAN_VS_HUMAN,
        GameMode.HUMAN_VS_AGENT,
        GameMode.AGENT_VS_AGENT,
    )

    def __init__(
        self,
        theme: Theme = DEFAULT_THEME,
        *,
        language: str = "en",
        agent_speed: str = "normal",
    ) -> None:
        self.theme = theme
        self.language = language if language in self.LANGUAGES else "en"
        self.agent_speed = agent_speed if agent_speed in self.AGENT_SPEEDS else "normal"
        self.target_index = 2
        self.mode = GameMode.HUMAN_VS_HUMAN
        self.sound_enabled = True
        self.resume_enabled = False
        self.agent_types = {"white": "heuristic", "black": "heuristic"}
        self.agent_levels = {"white": 3, "black": 3}
        self._title_font = make_font(76, self.language)
        self._subtitle_font = make_font(27, self.language)
        self._label_font = make_font(24, self.language)
        self._button_font = make_font(25, self.language)
        self._small_font = make_font(21, self.language)

    @property
    def match_target(self) -> int:
        return self.TARGETS[self.target_index]

    def set_language(self, language: str) -> None:
        """Change UI language and recreate fonts with the proper text direction."""
        if language not in self.LANGUAGES:
            raise ValueError("language must be en or fa")
        self.language = language
        self._title_font = make_font(76, language)
        self._subtitle_font = make_font(27, language)
        self._label_font = make_font(24, language)
        self._button_font = make_font(25, language)
        self._small_font = make_font(21, language)

    def participants(self) -> tuple[Participant, Participant]:
        """Build participant data for the currently selected game mode."""
        def agent(color: str, name: str) -> Participant:
            return Participant(
                name,
                ParticipantKind.AGENT,
                difficulty=self.agent_levels[color],
                agent_type=self.agent_types[color],
            )

        if self.mode is GameMode.HUMAN_VS_HUMAN:
            return (
                Participant("White", ParticipantKind.HUMAN),
                Participant("Black", ParticipantKind.HUMAN),
            )
        if self.mode is GameMode.HUMAN_VS_AGENT:
            return Participant("Human", ParticipantKind.HUMAN), agent("black", "Black Agent")
        return agent("white", "White Agent"), agent("black", "Black Agent")

    def draw(self, surface: pygame.Surface, mouse: tuple[int, int]) -> dict[str, Button]:
        surface.fill(self.theme.background)
        width, height = surface.get_size()
        title = render_text(
            self._title_font, tr("title", self.language), True, self.theme.text, self.language,
        )
        surface.blit(title, title.get_rect(center=(width // 2, 88)))
        subtitle = render_text(
            self._subtitle_font, tr("subtitle", self.language), True, self.theme.muted, self.language,
        )
        surface.blit(subtitle, subtitle.get_rect(center=(width // 2, 137)))

        card = pygame.Rect(width // 2 - 350, 166, 700, min(634, height - 188))
        pygame.draw.rect(surface, self.theme.panel, card, border_radius=20)
        center = width // 2
        buttons = {
            "start": Button(pygame.Rect(center - 200, 194, 400, 56), tr("start", self.language)),
            "resume": Button(pygame.Rect(center - 200, 262, 400, 48), tr("resume", self.language), self.resume_enabled),
            "mode_prev": Button(pygame.Rect(center - 246, 328, 48, 42), "‹"),
            "mode_next": Button(pygame.Rect(center + 198, 328, 48, 42), "›"),
            "target_minus": Button(pygame.Rect(center - 144, 386, 46, 40), "−"),
            "target_plus": Button(pygame.Rect(center + 98, 386, 46, 40), "+"),
            "sound": Button(
                pygame.Rect(center - 150, 558, 300, 40),
                tr("sound_on" if self.sound_enabled else "sound_off", self.language),
            ),
            "language_prev": Button(pygame.Rect(center - 170, 612, 44, 38), "‹"),
            "language_next": Button(pygame.Rect(center + 126, 612, 44, 38), "›"),
            "speed_prev": Button(pygame.Rect(center - 170, 668, 44, 38), "‹"),
            "speed_next": Button(pygame.Rect(center + 126, 668, 44, 38), "›"),
        }

        mode_key = {
            GameMode.HUMAN_VS_HUMAN: "human_human",
            GameMode.HUMAN_VS_AGENT: "human_agent",
            GameMode.AGENT_VS_AGENT: "agent_agent",
        }[self.mode]
        self._draw_centered(
            surface, f"{tr('mode', self.language)}: {tr(mode_key, self.language)}",
            (center, 349), self._label_font, self.theme.text,
        )
        self._draw_centered(
            surface, tr("match_length", self.language, score=self.match_target),
            (center, 406), self._label_font, self.theme.text,
        )

        for color, row_y in (("white", 456), ("black", 510)):
            active = self.mode is GameMode.AGENT_VS_AGENT or (
                self.mode is GameMode.HUMAN_VS_AGENT and color == "black"
            )
            color_key = "white_agent" if color == "white" else "black_agent"
            self._draw_centered(surface, tr(color_key, self.language), (center - 245, row_y + 20), self._small_font, self.theme.text)
            type_label = tr(self.agent_types[color], self.language)
            level_label = tr("level", self.language, level=self.agent_levels[color])
            buttons[f"{color}_type_prev"] = Button(pygame.Rect(center - 166, row_y, 38, 40), "‹", active)
            buttons[f"{color}_type_next"] = Button(pygame.Rect(center - 3, row_y, 38, 40), "›", active)
            buttons[f"{color}_level_prev"] = Button(pygame.Rect(center + 54, row_y, 38, 40), "−", active)
            buttons[f"{color}_level_next"] = Button(pygame.Rect(center + 132, row_y, 38, 40), "+", active)
            self._draw_centered(surface, type_label, (center - 65, row_y + 20), self._small_font, self.theme.text if active else self.theme.muted)
            self._draw_centered(surface, level_label, (center + 112, row_y + 20), self._small_font, self.theme.text if active else self.theme.muted)

        self._draw_centered(
            surface, f"{tr('language', self.language)}: {tr('english' if self.language == 'en' else 'persian', self.language)}",
            (center, 631), self._small_font, self.theme.text,
        )
        speed_label = tr(self.agent_speed, self.language)
        self._draw_centered(
            surface, f"{tr('move_speed', self.language)}: {speed_label}",
            (center, 687), self._small_font, self.theme.text,
        )
        speed_enabled = self.mode is not GameMode.HUMAN_VS_HUMAN
        buttons["speed_prev"].enabled = speed_enabled
        buttons["speed_next"].enabled = speed_enabled
        for button in buttons.values():
            button.draw(surface, self._button_font, mouse, theme=self.theme, language=self.language)
        footer = render_text(
            self._small_font, tr("footer", self.language), True, self.theme.muted, self.language,
        )
        surface.blit(footer, footer.get_rect(center=(center, card.bottom - 14)))
        return buttons

    def click(self, position: tuple[int, int], buttons: dict[str, Button]) -> str | None:
        if buttons["start"].contains(position):
            return "start"
        if buttons["resume"].contains(position):
            return "resume"
        if buttons["mode_prev"].contains(position):
            self._cycle_mode(-1)
            return "changed"
        if buttons["mode_next"].contains(position):
            self._cycle_mode(1)
            return "changed"
        if buttons["target_minus"].contains(position):
            self.target_index = max(0, self.target_index - 1)
            return "changed"
        if buttons["target_plus"].contains(position):
            self.target_index = min(len(self.TARGETS) - 1, self.target_index + 1)
            return "changed"
        if buttons["sound"].contains(position):
            self.sound_enabled = not self.sound_enabled
            return "sound"
        if buttons["language_prev"].contains(position) or buttons["language_next"].contains(position):
            index = self.LANGUAGES.index(self.language)
            direction = -1 if buttons["language_prev"].contains(position) else 1
            self.set_language(self.LANGUAGES[(index + direction) % len(self.LANGUAGES)])
            return "preferences"
        if self.mode is not GameMode.HUMAN_VS_HUMAN and (
            buttons["speed_prev"].contains(position) or buttons["speed_next"].contains(position)
        ):
            index = self.AGENT_SPEEDS.index(self.agent_speed)
            direction = -1 if buttons["speed_prev"].contains(position) else 1
            self.agent_speed = self.AGENT_SPEEDS[(index + direction) % len(self.AGENT_SPEEDS)]
            return "preferences"
        for color in ("white", "black"):
            if buttons[f"{color}_type_prev"].contains(position):
                self._cycle_agent_type(color, -1)
                return "changed"
            if buttons[f"{color}_type_next"].contains(position):
                self._cycle_agent_type(color, 1)
                return "changed"
            if buttons[f"{color}_level_prev"].contains(position):
                self.agent_levels[color] = max(1, self.agent_levels[color] - 1)
                return "changed"
            if buttons[f"{color}_level_next"].contains(position):
                self.agent_levels[color] = min(5, self.agent_levels[color] + 1)
                return "changed"
        return None

    def _cycle_mode(self, direction: int) -> None:
        index = self.MODES.index(self.mode)
        self.mode = self.MODES[(index + direction) % len(self.MODES)]

    def _cycle_agent_type(self, color: str, direction: int) -> None:
        index = self.AGENT_TYPES.index(self.agent_types[color])
        self.agent_types[color] = self.AGENT_TYPES[(index + direction) % len(self.AGENT_TYPES)]

    def _draw_centered(
        self,
        surface: pygame.Surface,
        text: str,
        center: tuple[int, int],
        font: pygame.font.Font,
        color: tuple[int, int, int],
    ) -> None:
        rendered = render_text(font, text, True, color, self.language)
        surface.blit(rendered, rendered.get_rect(center=center))
