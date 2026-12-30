"""Dice rolls."""

import secrets
lazy import random

SYSTEM_RANDOM = secrets.SystemRandom()

DIE_SIZES = (4, 6, 8, 10, 12, 20, 100)
MAX_DICE = 100


def roll_dice(num_dice: int, num_sides: int, rng: random.Random = SYSTEM_RANDOM) -> list[int]:
    """Roll dice and return each result."""
    return [rng.randint(1, num_sides) for _ in range(num_dice)]


def roll_ability_score(rng: random.Random = SYSTEM_RANDOM) -> int:
    """Roll four six-sided dice and add the highest three."""
    return sum(sorted(roll_dice(4, 6, rng))[1:])
