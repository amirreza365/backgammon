"""Immutable checker-count board representation and state transitions."""

from __future__ import annotations

from dataclasses import dataclass, field

from backgammon.core.player import Player
from backgammon.errors import BackgammonError

POINT_COUNT = 24
CHECKERS_PER_PLAYER = 15


def _standard_points() -> tuple[int, ...]:
    points = [0] * POINT_COUNT
    # Positive counts are white; negative counts are black.
    for point, count in ((23, 2), (12, 5), (7, 3), (5, 5)):
        points[point] = count
    for point, count in ((0, 2), (11, 5), (16, 3), (18, 5)):
        points[point] = -count
    return tuple(points)


@dataclass(frozen=True, slots=True)
class Board:
    """A board has 24 signed point counts, plus bar and borne-off counts."""

    points: tuple[int, ...] = field(default_factory=_standard_points)
    bar: tuple[int, int] = (0, 0)
    off: tuple[int, int] = (0, 0)

    def __post_init__(self) -> None:
        if len(self.points) != POINT_COUNT:
            raise ValueError(f"A backgammon board must have {POINT_COUNT} points.")
        if len(self.bar) != 2 or len(self.off) != 2:
            raise ValueError("bar and off must each contain (white, black) counts.")
        if any(type(value) is not int for value in (*self.points, *self.bar, *self.off)):
            raise ValueError("Checker counts must be integers.")
        if any(value < 0 for value in (*self.bar, *self.off)):
            raise ValueError("Bar and borne-off counts cannot be negative.")
        for player in Player:
            total = sum(max(0, n * int(player)) for n in self.points)
            total += self.bar[player.index] + self.off[player.index]
            if total != CHECKERS_PER_PLAYER:
                raise ValueError(
                    f"{player.name} must have exactly {CHECKERS_PER_PLAYER} checkers; found {total}."
                )

    @classmethod
    def standard(cls) -> Board:
        """Create the standard starting arrangement."""
        return cls()

    def count_at(self, point: int, player: Player) -> int:
        """Return one player's checker count at a point."""
        if not 0 <= point < POINT_COUNT:
            raise IndexError("Point must be between 0 and 23.")
        return max(0, self.points[point] * int(player))

    def checker_count(self, player: Player) -> int:
        """Return all checkers owned by a player, including bar and borne off."""
        return (
            sum(self.count_at(point, player) for point in range(POINT_COUNT))
            + self.bar[player.index]
            + self.off[player.index]
        )

    def all_in_home(self, player: Player) -> bool:
        """Whether every checker still in play is in the player's home board."""
        if self.bar[player.index]:
            return False
        home = range(0, 6) if player is Player.WHITE else range(18, 24)
        return all(
            self.count_at(point, player) == 0
            for point in range(POINT_COUNT)
            if point not in home
        )

    def apply_move(self, player: Player, from_point: int, to_point: int) -> Board:
        """Apply a previously validated move and return a new board."""
        from backgammon.core.move import BAR, OFF

        points = list(self.points)
        bars = list(self.bar)
        borne_off = list(self.off)

        if from_point == BAR:
            if bars[player.index] == 0:
                raise BackgammonError("There is no checker on the bar to enter.")
            bars[player.index] -= 1
        elif 0 <= from_point < POINT_COUNT:
            if self.count_at(from_point, player) == 0:
                raise BackgammonError("The selected point has no checker for this player.")
            points[from_point] -= int(player)
        else:
            raise BackgammonError("Invalid checker source.")

        if to_point == OFF:
            borne_off[player.index] += 1
        elif 0 <= to_point < POINT_COUNT:
            if self.count_at(to_point, player.opponent) == 1:
                points[to_point] += int(player)
                bars[player.opponent.index] += 1
            if self.count_at(to_point, player.opponent) >= 2:
                raise BackgammonError("The destination point is blocked.")
            points[to_point] += int(player)
        else:
            raise BackgammonError("Invalid checker destination.")

        return Board(tuple(points), tuple(bars), tuple(borne_off))
