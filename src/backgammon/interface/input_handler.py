"""Translate mouse positions into UI selections and already-legal moves."""

from __future__ import annotations

import pygame

from backgammon.core.move import BAR, OFF, Move
from backgammon.interface.board_renderer import BoardGeometry


class InputHandler:
    """Track a selected source/die and resolve clicks against legal moves."""

    def __init__(self) -> None:
        self.selected_source: int | None = None
        self.selected_die: int | None = None
        self.drag_position: tuple[int, int] | None = None

    def reset(self) -> None:
        self.selected_source = None
        self.selected_die = None
        self.drag_position = None

    def begin_drag(self, position: tuple[int, int]) -> None:
        """Lift the selected checker from the top of its stack."""
        if self.selected_source is not None:
            self.drag_position = position

    def move_drag(self, position: tuple[int, int]) -> None:
        """Track a lifted checker while the left mouse button is held."""
        if self.drag_position is not None:
            self.drag_position = position

    def end_drag(self) -> None:
        """Drop the lifted-checker visual while retaining click selection."""
        self.drag_position = None

    def click_die(self, position: tuple[int, int], die_rects: tuple[tuple[pygame.Rect, int], ...]) -> bool:
        for rect, value in die_rects:
            if rect.collidepoint(position):
                self.selected_die = value
                return True
        return False

    @staticmethod
    def point_at(
        position: tuple[int, int],
        geometry: BoardGeometry,
        off_rect: pygame.Rect,
    ) -> int | None:
        if off_rect.collidepoint(position):
            return OFF
        if geometry.bar_rect.collidepoint(position):
            return BAR
        return geometry.point_at(position)

    def select_source(self, source: int, legal_moves: tuple[Move, ...]) -> bool:
        if not any(move.from_point == source for move in legal_moves):
            return False
        self.selected_source = source
        return True

    def resolve_destination(self, destination: int, legal_moves: tuple[Move, ...]) -> Move | None:
        candidates = [
            move for move in legal_moves
            if move.from_point == self.selected_source and move.to_point == destination
            and (self.selected_die is None or move.die == self.selected_die)
        ]
        if not candidates:
            return None
        return min(candidates, key=lambda move: move.die)
