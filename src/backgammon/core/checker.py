"""Checker identity for UI and serialization boundaries."""

from dataclasses import dataclass

from backgammon.core.player import Player


@dataclass(frozen=True, slots=True)
class Checker:
    """A checker belongs to exactly one player."""

    player: Player
