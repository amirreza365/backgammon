"""Player identity and movement direction."""

from __future__ import annotations

from enum import IntEnum


class Player(IntEnum):
    """The two sides; WHITE moves toward point 0, BLACK toward point 23."""

    WHITE = 1
    BLACK = -1

    @property
    def index(self) -> int:
        """Index used by two-element per-player tuples (white, black)."""
        return 0 if self is Player.WHITE else 1

    @property
    def opponent(self) -> Player:
        """Return the opposing player."""
        return Player.BLACK if self is Player.WHITE else Player.WHITE
