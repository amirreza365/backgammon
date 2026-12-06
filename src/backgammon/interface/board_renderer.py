"""Draw the board, stacks, dice, and legal-move highlights."""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from backgammon.core.board import Board
from backgammon.core.move import BAR, OFF, Move
from backgammon.core.player import Player
from backgammon.interface.localization import localize_digits, make_font, render_text
from backgammon.interface.theme import DEFAULT_THEME, Theme


@dataclass(frozen=True, slots=True)
class BoardGeometry:
    """Shared board bounds for renderer and mouse input."""

    rect: pygame.Rect
    inner_margin: int = 24
    bar_width: int = 48

    @property
    def slot_width(self) -> float:
        return (self.rect.width - self.inner_margin * 2 - self.bar_width) / 12

    @property
    def center_y(self) -> int:
        return self.rect.centery

    @property
    def bar_rect(self) -> pygame.Rect:
        x = self.rect.centerx - self.bar_width // 2
        return pygame.Rect(x, self.rect.y + 16, self.bar_width, self.rect.height - 32)

    def point_slot(self, point: int) -> tuple[int, bool]:
        """Map a numbered point to (visual slot, top-half flag)."""
        if 12 <= point <= 17:
            return point - 12, True
        if 18 <= point <= 23:
            return point - 11, True
        if 6 <= point <= 11:
            return 11 - point, False
        if 0 <= point <= 5:
            return 12 - point, False
        raise ValueError("Point must be between 0 and 23.")

    def point_center_x(self, point: int) -> int:
        slot, _ = self.point_slot(point)
        start = self.rect.x + self.inner_margin
        if slot >= 7:
            return round(start + 6 * self.slot_width + self.bar_width + (slot - 7 + 0.5) * self.slot_width)
        return round(start + (slot + 0.5) * self.slot_width)

    def point_area(self, point: int) -> pygame.Rect:
        slot, top = self.point_slot(point)
        x = self.rect.x + self.inner_margin
        if slot >= 7:
            x += round(6 * self.slot_width + self.bar_width + (slot - 7) * self.slot_width)
        else:
            x += round(slot * self.slot_width)
        half_height = self.rect.height // 2
        if top:
            return pygame.Rect(x, self.rect.y + 12, round(self.slot_width), half_height - 22)
        return pygame.Rect(x, self.center_y + 10, round(self.slot_width), half_height - 22)

    def point_at(self, position: tuple[int, int]) -> int | None:
        """Return the point under the cursor, excluding the central bar."""
        if not self.rect.collidepoint(position) or self.bar_rect.collidepoint(position):
            return None
        for point in range(24):
            if self.point_area(point).collidepoint(position):
                return point
        return None


class BoardRenderer:
    """Render backgammon state without changing it or implementing its rules."""

    def __init__(self, theme: Theme = DEFAULT_THEME) -> None:
        self.theme = theme
        self._counter_font = pygame.font.Font(None, 22)
        self._small_font = pygame.font.Font(None, 18)
        self._bar_font = pygame.font.Font(None, 20)
        self._dice_font = pygame.font.Font(None, 42)
        self._localized_fonts: dict[tuple[int, str], pygame.font.Font] = {}

    def _font(self, size: int, language: str) -> pygame.font.Font:
        key = (size, language)
        if key not in self._localized_fonts:
            self._localized_fonts[key] = make_font(size, language)
        return self._localized_fonts[key]

    @staticmethod
    def dice_rects(rect: pygame.Rect) -> tuple[pygame.Rect, pygame.Rect]:
        size = min(56, (rect.width - 18) // 2)
        gap = 10
        start_x = rect.centerx - size - gap // 2
        return (
            pygame.Rect(start_x, rect.y, size, size),
            pygame.Rect(start_x + size + gap, rect.y, size, size),
        )

    def draw(
        self,
        surface: pygame.Surface,
        board: Board,
        geometry: BoardGeometry,
        *,
        legal_moves: tuple[Move, ...] = (),
        selected_source: int | None = None,
        selected_die: int | None = None,
        animated_checker: tuple[Player, tuple[int, int]] | None = None,
        dragged_checker: tuple[Player, int, tuple[int, int]] | None = None,
        language: str = "en",
    ) -> None:
        self._draw_wood(surface, geometry)
        legal_sources = {move.from_point for move in legal_moves}
        legal_targets = {
            move.to_point for move in legal_moves
            if selected_source is not None and move.from_point == selected_source
            and (selected_die is None or move.die == selected_die)
        }

        for point in range(24):
            self._draw_point(surface, geometry, point)
            count = board.count_at(point, Player.WHITE) or board.count_at(point, Player.BLACK)
            if count:
                owner = Player.WHITE if board.count_at(point, Player.WHITE) else Player.BLACK
                visible_count = count - int(
                    dragged_checker is not None
                    and dragged_checker[1] == point
                    and dragged_checker[0] is owner
                )
                if visible_count:
                    self._draw_stack(surface, geometry, point, owner, visible_count, language)
            if point in legal_targets:
                self._highlight_point(surface, geometry, point, self.theme.success)
            if point == selected_source:
                self._highlight_point(surface, geometry, point, self.theme.accent)
            elif point in legal_sources:
                self._highlight_point(surface, geometry, point, self.theme.accent, outline_only=True)

        hidden_bar_player = (
            dragged_checker[0]
            if dragged_checker is not None and dragged_checker[1] == BAR
            else None
        )
        self._draw_bar(surface, board, geometry, hidden_player=hidden_bar_player, language=language)
        self._draw_point_numbers(surface, geometry, language)
        if dragged_checker:
            player, _source, center = dragged_checker
            self._draw_checker(surface, center, 19, player)
            pygame.draw.circle(surface, self.theme.accent, center, 22, 2)
        if animated_checker:
            player, center = animated_checker
            self._draw_checker(surface, center, 18, player)
            pygame.draw.circle(surface, self.theme.accent, center, 21, 2)

    def draw_dice(
        self,
        surface: pygame.Surface,
        first: int | None,
        second: int | None,
        rect: pygame.Rect,
        *,
        remaining: tuple[int, ...] = (),
        language: str = "en",
    ) -> None:
        """Draw the last/current dice and highlight dice that remain playable."""
        values = (first, second)
        for die_rect, value in zip(self.dice_rects(rect), values):
            active = value is not None and value in remaining
            fill = self.theme.checker_light if active or not remaining else self.theme.panel_light
            pygame.draw.rect(surface, fill, die_rect, border_radius=10)
            pygame.draw.rect(surface, self.theme.accent if active else self.theme.muted, die_rect, 2, border_radius=10)
            if value is not None:
                text = render_text(
                    self._font(42, language), localize_digits(value, language), True,
                    self.theme.checker_dark if active or not remaining else self.theme.muted, language,
                )
                surface.blit(text, text.get_rect(center=die_rect.center))

    def _draw_wood(self, surface: pygame.Surface, geometry: BoardGeometry) -> None:
        pygame.draw.rect(surface, self.theme.board_edge, geometry.rect, border_radius=20)
        inner = geometry.rect.inflate(-14, -14)
        pygame.draw.rect(surface, self.theme.board_inner, inner, border_radius=14)
        # Lacquered walnut and turquoise inlay inspired by Persian marquetry.
        pygame.draw.rect(surface, self.theme.accent, inner.inflate(-8, -8), 2, border_radius=11)
        pygame.draw.rect(surface, self.theme.point_red, inner.inflate(-14, -14), 2, border_radius=9)
        inset = inner.inflate(-24, -24)
        for x in (inset.left + 17, inset.right - 17):
            for y in (inset.top + 17, inset.bottom - 17):
                self._draw_rosette(surface, (x, y), 10)
        pygame.draw.rect(surface, self.theme.board_edge, geometry.bar_rect, border_radius=5)
        pygame.draw.rect(surface, self.theme.accent, geometry.bar_rect.inflate(-8, -8), 2, border_radius=4)
        self._draw_rosette(surface, (geometry.bar_rect.centerx, geometry.center_y), 12)
        pygame.draw.line(surface, self.theme.board_edge, (inner.left + 8, geometry.center_y), (inner.right - 8, geometry.center_y), 2)

    def _draw_rosette(self, surface: pygame.Surface, center: tuple[int, int], radius: int) -> None:
        """Paint a small eight-point geometric inlay without covering the board."""
        x, y = center
        outer: list[tuple[int, int]] = []
        inner: list[tuple[int, int]] = []
        for index in range(16):
            angle = index * math.pi / 8
            distance = radius if index % 2 == 0 else radius * 0.46
            outer.append((round(x + distance * math.cos(angle)), round(y + distance * math.sin(angle))))
            distance = radius * 0.38 if index % 2 == 0 else radius * 0.2
            inner.append((round(x + distance * math.cos(angle)), round(y + distance * math.sin(angle))))
        pygame.draw.polygon(surface, self.theme.accent, outer, width=1)
        pygame.draw.polygon(surface, self.theme.point_red, inner)

    def _draw_point(self, surface: pygame.Surface, geometry: BoardGeometry, point: int) -> None:
        area = geometry.point_area(point)
        center_x = area.centerx
        color = self.theme.point_red if point % 2 == 0 else self.theme.point_light
        if area.top < geometry.center_y:
            points = ((area.left + 4, area.top), (area.right - 4, area.top), (center_x, area.bottom))
        else:
            points = ((area.left + 4, area.bottom), (area.right - 4, area.bottom), (center_x, area.top))
        pygame.draw.polygon(surface, color, points)

    def _draw_stack(
        self,
        surface: pygame.Surface,
        geometry: BoardGeometry,
        point: int,
        player: Player,
        count: int,
        language: str,
    ) -> None:
        area = geometry.point_area(point)
        diameter = max(30, min(44, round(geometry.slot_width - 12)))
        step = max(27, min(33, diameter - 10))
        visible = min(count, 5)
        top = area.top < geometry.center_y
        for index in range(visible):
            y = area.top + diameter // 2 + index * step if top else area.bottom - diameter // 2 - index * step
            self._draw_checker(surface, (area.centerx, y), diameter // 2 - 1, player)
        if count > visible:
            label = render_text(
                self._font(22, language), localize_digits(count, language), True, self.theme.text, language,
            )
            label_rect = label.get_rect(center=(area.centerx, area.top + 15 if top else area.bottom - 15))
            surface.blit(label, label_rect)

    def _draw_bar(
        self,
        surface: pygame.Surface,
        board: Board,
        geometry: BoardGeometry,
        *,
        hidden_player: Player | None = None,
        language: str = "en",
    ) -> None:
        for player in Player:
            count = board.bar[player.index] - int(hidden_player is player)
            if count == 0:
                continue
            x = geometry.bar_rect.centerx
            y0 = geometry.center_y - 14 if player is Player.WHITE else geometry.center_y + 14
            sign = -1 if player is Player.WHITE else 1
            for index in range(min(count, 4)):
                self._draw_checker(surface, (x, y0 + sign * index * 25), 16, player)
            text = render_text(
                self._font(20, language), localize_digits(count, language), True, self.theme.text, language,
            )
            surface.blit(text, text.get_rect(center=(x, geometry.center_y + sign * 110)))

    def _draw_checker(
        self,
        surface: pygame.Surface,
        center: tuple[int, int],
        radius: int,
        player: Player,
    ) -> None:
        fill = self.theme.checker_light if player is Player.WHITE else self.theme.checker_dark
        rim = self.theme.board_edge if player is Player.WHITE else self.theme.accent
        pygame.draw.circle(surface, rim, center, radius + 2)
        pygame.draw.circle(surface, fill, center, radius)
        pygame.draw.circle(surface, self.theme.accent if player is Player.BLACK else (255, 255, 255), center, radius - 4, 1)

    def _draw_point_numbers(self, surface: pygame.Surface, geometry: BoardGeometry, language: str) -> None:
        for point in range(24):
            area = geometry.point_area(point)
            text = render_text(
                self._font(18, language), localize_digits(point + 1, language),
                True, self.theme.board_edge, language,
            )
            y = area.top + 6 if area.top < geometry.center_y else area.bottom - 14
            surface.blit(text, text.get_rect(center=(area.centerx, y)))

    def _highlight_point(
        self,
        surface: pygame.Surface,
        geometry: BoardGeometry,
        point: int,
        color: tuple[int, int, int],
        outline_only: bool = False,
    ) -> None:
        area = geometry.point_area(point)
        center_x = area.centerx
        if area.top < geometry.center_y:
            points = ((area.left + 2, area.top), (area.right - 2, area.top), (center_x, area.bottom))
        else:
            points = ((area.left + 2, area.bottom), (area.right - 2, area.bottom), (center_x, area.top))
        if outline_only:
            pygame.draw.polygon(surface, color, points, width=3)
        else:
            overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            pygame.draw.polygon(overlay, (*color, 72), points)
            surface.blit(overlay, (0, 0))
            pygame.draw.polygon(surface, color, points, width=3)
