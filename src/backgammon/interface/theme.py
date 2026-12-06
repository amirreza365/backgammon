"""Color and geometry constants for the desktop interface."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Theme:
    background: tuple[int, int, int] = (18, 28, 40)
    panel: tuple[int, int, int] = (30, 45, 59)
    panel_light: tuple[int, int, int] = (43, 62, 76)
    board_edge: tuple[int, int, int] = (104, 60, 39)
    board_wood: tuple[int, int, int] = (159, 108, 66)
    board_inner: tuple[int, int, int] = (222, 190, 137)
    point_light: tuple[int, int, int] = (242, 218, 171)
    point_red: tuple[int, int, int] = (22, 111, 113)
    checker_light: tuple[int, int, int] = (244, 239, 222)
    checker_dark: tuple[int, int, int] = (37, 43, 47)
    accent: tuple[int, int, int] = (223, 180, 99)
    accent_hover: tuple[int, int, int] = (244, 208, 134)
    text: tuple[int, int, int] = (243, 237, 220)
    muted: tuple[int, int, int] = (173, 185, 185)
    success: tuple[int, int, int] = (101, 177, 133)
    danger: tuple[int, int, int] = (218, 111, 92)


DEFAULT_THEME = Theme()
