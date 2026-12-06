import random

import pytest

from backgammon.core.dice import DiceRoll


def test_double_has_four_uses() -> None:
    assert DiceRoll(4, 4).dice == (4, 4, 4, 4)


def test_non_double_has_two_values() -> None:
    assert DiceRoll(2, 5).dice == (2, 5)


@pytest.mark.parametrize("first,second", [(0, 2), (7, 3), (1, 8)])
def test_invalid_die_value_is_rejected(first: int, second: int) -> None:
    with pytest.raises(ValueError):
        DiceRoll(first, second)


def test_roll_supports_seeded_random_generator() -> None:
    rng_a = random.Random(31)
    rng_b = random.Random(31)

    assert DiceRoll.roll(rng_a) == DiceRoll.roll(rng_b)
