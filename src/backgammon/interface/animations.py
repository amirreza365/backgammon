"""Small non-blocking dice and checker animations with optional sound."""

from __future__ import annotations

import array
import math
import random
import time
from dataclasses import dataclass

import pygame

from backgammon.core.player import Player


@dataclass(slots=True)
class DiceRollAnimation:
    """Display rapidly changing dice faces before revealing the actual roll."""

    duration: float = 0.38
    started_at: float = 0.0
    final_roll: tuple[int, int] | None = None
    active: bool = False

    def start(self, final_roll: tuple[int, int]) -> None:
        self.final_roll = final_roll
        self.started_at = time.perf_counter()
        self.active = True

    def values(self, now: float | None = None) -> tuple[int, int] | None:
        if not self.active or self.final_roll is None:
            return self.final_roll
        elapsed = (time.perf_counter() if now is None else now) - self.started_at
        if elapsed >= self.duration:
            self.active = False
            return self.final_roll
        return random.randint(1, 6), random.randint(1, 6)


@dataclass(slots=True)
class CheckerAnimation:
    """Interpolate a checker between source and destination pixel centers."""

    player: Player
    start: tuple[int, int]
    end: tuple[int, int]
    started_at: float
    duration: float = 0.22

    def position(self, now: float | None = None) -> tuple[int, int] | None:
        elapsed = (time.perf_counter() if now is None else now) - self.started_at
        if elapsed >= self.duration:
            return None
        progress = max(0.0, elapsed / self.duration)
        eased = progress * progress * (3 - 2 * progress)
        return (
            round(self.start[0] + (self.end[0] - self.start[0]) * eased),
            round(self.start[1] + (self.end[1] - self.start[1]) * eased),
        )


class SoundEffects:
    """Generate a short local click tone; sound remains optional."""

    def __init__(self) -> None:
        self._enabled = True
        self._sound: pygame.mixer.Sound | None = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22_050, size=-16, channels=1)
            rate = 22_050
            samples = array.array(
                "h",
                (
                    int(1800 * math.sin(2 * math.pi * 640 * index / rate) * math.exp(-index / 1600))
                    for index in range(2205)
                ),
            )
            self._sound = pygame.mixer.Sound(buffer=samples.tobytes())
            self._sound.set_volume(0.2)
        except pygame.error:
            self._sound = None

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled

    def play_click(self) -> None:
        if self._enabled and self._sound is not None:
            self._sound.play()
