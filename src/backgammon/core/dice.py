"""Dice values and roll generation."""

from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DiceRoll:
    """One two-die roll; doubles provide four uses of the same value."""

    first: int
    second: int

    def __post_init__(self) -> None:
        if not 1 <= self.first <= 6 or not 1 <= self.second <= 6:
            raise ValueError("Each die must have a value from 1 to 6.")

    @property
    def dice(self) -> tuple[int, ...]:
        """Return the playable die values, expanding doubles to four moves."""
        if self.first == self.second:
            return (self.first,) * 4
        return self.first, self.second

    @classmethod
    def roll(cls, rng: random.Random | random.SystemRandom | None = None) -> DiceRoll:
        """Roll two independent six-sided dice."""
        roller = rng or random.SystemRandom()
        return cls(roller.randint(1, 6), roller.randint(1, 6))
