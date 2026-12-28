"""Tests for dice rolls."""

import random

from dnd.dice import roll_ability_score, roll_dice


class FixedRolls(random.Random):
    """A random source that returns the given rolls in order."""

    def __init__(self, *rolls: int) -> None:
        """Store the rolls to return."""
        super().__init__()
        self.rolls = list(rolls)

    def randint(self, a: int, b: int) -> int:
        """Return the next roll."""
        roll = self.rolls.pop(0)
        assert a <= roll <= b
        return roll


def test_roll_dice_returns_one_result_per_die() -> None:
    """Test the number and range of rolls."""
    rolls = roll_dice(1000, 6, random.Random(1))
    assert len(rolls) == 1000
    assert set(rolls) == {1, 2, 3, 4, 5, 6}


def test_roll_dice_repeats_with_the_same_seed() -> None:
    """Test that the random source decides the result."""
    assert roll_dice(10, 20, random.Random(7)) == roll_dice(10, 20, random.Random(7))


def test_roll_zero_dice() -> None:
    """Test that rolling nothing gives nothing."""
    assert roll_dice(0, 6) == []


def test_ability_score_drops_the_lowest_die() -> None:
    """Test that only the highest three dice count."""
    assert roll_ability_score(FixedRolls(3, 1, 6, 5)) == 14


def test_ability_score_drops_only_one_of_equal_dice() -> None:
    """Test a tie for the lowest die."""
    assert roll_ability_score(FixedRolls(2, 2, 2, 2)) == 6
