"""Single checker move notation."""

from __future__ import annotations

from dataclasses import dataclass

BAR = -1
OFF = 24


@dataclass(frozen=True, slots=True)
class Move:
    """Move one checker by a specific die; BAR/OFF mark entry and bearing off."""

    from_point: int
    to_point: int
    die: int

    def __post_init__(self) -> None:
        if not 1 <= self.die <= 6:
            raise ValueError("A move must use a die from 1 to 6.")
        if self.from_point != BAR and not 0 <= self.from_point < 24:
            raise ValueError("Move source must be a board point or BAR.")
        if self.to_point != OFF and not 0 <= self.to_point < 24:
            raise ValueError("Move destination must be a board point or OFF.")

    def __str__(self) -> str:
        source = "bar" if self.from_point == BAR else str(self.from_point + 1)
        destination = "off" if self.to_point == OFF else str(self.to_point + 1)
        return f"{source}/{destination} (die {self.die})"
