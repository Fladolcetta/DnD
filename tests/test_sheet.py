"""Tests for reading the sheet's form."""

import pytest

from dnd.sheet import NUMBER_FIELDS, TEXT_FIELDS, parse_sheet


def test_empty_form_gives_blank_fields() -> None:
    """Test that unchecked checkboxes are left out."""
    assert parse_sheet({}) == dict.fromkeys((*NUMBER_FIELDS, *TEXT_FIELDS), "")


def test_unknown_fields_are_ignored() -> None:
    """Test that a form can't store anything else."""
    assert "level" not in parse_sheet({"level": "20"})


def test_line_breaks_are_stored_one_way() -> None:
    """Test the line breaks that browsers send."""
    assert parse_sheet({"equipment": "Rope\r\nBow"})["equipment"] == "Rope\nBow"


@pytest.mark.parametrize(
    ("value", "stored"), [("", ""), (" 7 ", "7"), ("007", "7"), ("0", "0"), ("1000000", "1000000")]
)
def test_numbers(value, stored) -> None:
    """Test the whole numbers that are allowed."""
    assert parse_sheet({"gp": value})["gp"] == stored


@pytest.mark.parametrize("value", ["-1", "1.5", "1_0", "²", "1000001", "9" * 5000])
def test_bad_numbers_are_rejected(value) -> None:
    """Test values that aren't a whole number in range."""
    with pytest.raises(ValueError, match="gp must be a whole number"):
        parse_sheet({"gp": value})
