"""Tests for the pages, through Flask's test client and a real database."""

import re

import pytest
from flask.testing import FlaskClient

from dnd.rules import Ability
from dnd.storage import list_characters
from main import app

MANUAL_ELF = {
    "submit": "submit",
    "create_type": "manual",
    "name": "Legolas",
    "race": "Elf",
    "character_class": "Ranger",
    **{ability.value: "10" for ability in Ability},
}


@pytest.fixture(name="client")
def fixture_client() -> FlaskClient:
    """Return a client for the app."""
    return app.test_client()


@pytest.mark.parametrize("path", ["/roll", "/races", "/classes", "/character_sheet", "/table"])
def test_pages_load(client, path) -> None:
    """Test that every page works with an empty database."""
    assert client.get(path).status_code == 200


def test_home_redirects_to_roll(client) -> None:
    """Test the home page."""
    assert client.get("/").location == "roll"


def test_opening_the_create_form_saves_nothing(client) -> None:
    """Test the form before it is submitted."""
    client.get("/character_sheet")
    assert list_characters() == []


def test_created_character_looks_the_same_when_loaded(client) -> None:
    """Test that creating and loading show the same sheet."""
    created = client.get("/character_sheet", query_string=MANUAL_ELF)
    assert created.status_code == 200
    assert '<input name="race" value="Elf" />' in created.text
    for _ in range(3):
        assert client.get("/load_character?char_id=1").text == created.text


def test_create_with_rolled_stats(client) -> None:
    """Test the other creation type."""
    client.get("/character_sheet", query_string={**MANUAL_ELF, "create_type": "roll"})
    (character,) = list_characters()
    assert (character.name, character.race, character.dnd_class) == ("Legolas", "Elf", "Ranger")


def test_table_puts_values_under_the_right_headings(client) -> None:
    """Test every column, with a different score for each ability."""
    scores = {ability.value: str(score) for score, ability in enumerate(Ability, start=11)}
    client.get("/character_sheet", query_string={**MANUAL_ELF, **scores})
    table = client.get("/table").text
    headings = re.findall(r"<th>(.*?)</th>", table)
    values = re.findall(r"<td>(.*?)</td>", table)
    row = dict(zip(headings, values, strict=False))
    assert row == {
        "ID": "1",
        "Name": "Legolas",
        "Race": "Elf",
        "Class": "Ranger",
        "Str": "11",
        "Dex": "14",  # 12 + 2 for an Elf
        "Con": "13",
        "Int": "15",  # 14 + 1 for an Elf
        "Wis": "15",
        "Cha": "16",
    }
    assert "/load_character?char_id=1" in table


def test_roll_check(client) -> None:
    """Test a skill check: a d20 plus 3 for a proficient Elf with 12 Dexterity."""
    client.get("/character_sheet", query_string=MANUAL_ELF)
    check = {"char_id": "1", "check_type": "skill", "check": "Stealth"}
    for _ in range(50):
        assert 4 <= int(client.post("/roll_check", json=check).json["result"]) <= 23


def test_missing_character_is_not_found(client) -> None:
    """Test an id that was never saved, on both routes that take one."""
    check = {"char_id": "9", "check_type": "death", "check": ""}
    assert client.get("/load_character?char_id=9").status_code == 404
    assert client.post("/roll_check", json=check).status_code == 404
