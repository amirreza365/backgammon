"""Small mouse-aware button primitive."""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from backgammon.interface.theme import DEFAULT_THEME, Theme
from backgammon.interface.localization import render_text


@dataclass(slots=True)
class Button:
    """Button layout, text, and enabled state."""

    rect: pygame.Rect
    label: str
    enabled: bool = True

    def contains(self, position: tuple[int, int]) -> bool:
        return self.enabled and self.rect.collidepoint(position)

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        mouse_position: tuple[int, int],
        *,
        theme: Theme = DEFAULT_THEME,
        selected: bool = False,
        language: str = "en",
    ) -> None:
        hovered = self.enabled and self.rect.collidepoint(mouse_position)
        fill = theme.accent_hover if hovered else theme.accent
        if selected:
            fill = theme.success
        if not self.enabled:
            fill = theme.panel_light
        pygame.draw.rect(surface, fill, self.rect, border_radius=10)
        pygame.draw.rect(surface, theme.board_edge, self.rect, width=1, border_radius=10)
        color = theme.checker_dark if self.enabled else theme.muted
        text = render_text(font, self.label, True, color, language)
        max_width = max(1, self.rect.width - 16)
        if text.get_width() > max_width:
            height = max(1, round(text.get_height() * max_width / text.get_width()))
            text = pygame.transform.smoothscale(text, (max_width, height))
        surface.blit(text, text.get_rect(center=self.rect.center))
