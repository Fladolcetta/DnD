"""Dice rolls."""

import random
import secrets

SYSTEM_RANDOM = secrets.SystemRandom()


def roll_dice(num_dice: int, num_sides: int, rng: random.Random = SYSTEM_RANDOM) -> list[int]:
    """Roll dice and return each result."""
    return [rng.randint(1, num_sides) for _ in range(num_dice)]


def roll_ability_score(rng: random.Random = SYSTEM_RANDOM) -> int:
    """Roll four six-sided dice and add the highest three."""
    return sum(sorted(roll_dice(4, 6, rng))[1:])
