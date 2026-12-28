"""Tests for the pages, through Flask's test client and a real database."""

import re

import pytest
from flask.testing import FlaskClient

from dnd.app import create_app
from dnd.rules import CLASSES, RACES, Ability
from dnd.storage import list_characters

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
    return create_app().test_client()


@pytest.mark.parametrize("path", ["/roll", "/races", "/classes", "/character_sheet", "/table"])
def test_pages_load(client, path) -> None:
    """Test that every page works with an empty database."""
    assert client.get(path).status_code == 200


def test_home_redirects_to_roll(client) -> None:
    """Test the home page."""
    assert client.get("/").location == "/roll"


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


def visible_text(html) -> str:
    """Return the text of the right-hand panel, on one line."""
    panel = html.split('<div class="right">')[1]
    return " ".join(re.sub(r"<[^>]*>", " ", panel).split())


@pytest.mark.parametrize(
    ("modifier", "rolls", "expected"),
    [
        ("1", [6, 5], "Rolling 2d6 + 1 Total Roll with Modifier : 12 Individual Rolls: - 6 - 5 Critical Success!"),
        ("-3", [1, 5], "Rolling 2d6 - 3 Total Roll with Modifier : 3 Individual Rolls: - 1 - 5 Critical Fail!"),
        ("", [2, 5], "Rolling 2d6 + 0 Total Roll with Modifier : 7 Individual Rolls: - 2 - 5"),
    ],
)
def test_roll_shows_the_result(client, monkeypatch, modifier, rolls, expected) -> None:
    """Test the total, each die and the critical messages."""
    monkeypatch.setattr(
        "dnd.routes.roll_dice", lambda num_dice, num_sides: rolls if (num_dice, num_sides) == (2, 6) else []
    )
    page = client.get(f"/roll?submit=submit&num_sides=6&num_dice=2&modifier={modifier}")
    assert visible_text(page.text) == expected


@pytest.mark.parametrize("num_sides", [4, 6, 8, 10, 12, 20, 100])
@pytest.mark.parametrize("num_dice", [1, 100])
def test_roll_accepts_every_offered_size(client, num_sides, num_dice) -> None:
    """Test the smallest and largest number of dice."""
    page = client.get(f"/roll?submit=submit&num_sides={num_sides}&num_dice={num_dice}")
    assert page.status_code == 200
    assert f"Rolling {num_dice}d{num_sides}" in page.text


@pytest.mark.parametrize(
    ("query", "message"),
    [
        ("num_dice=0", "num_dice must be between 1 and 100."),
        ("num_dice=101", "num_dice must be between 1 and 100."),
        ("num_dice=-1", "num_dice must be between 1 and 100."),
        ("num_sides=7", "num_sides must be one of 4, 6, 8, 10, 12, 20, 100."),
        ("num_sides=0", "num_sides must be one of 4, 6, 8, 10, 12, 20, 100."),
        ("num_dice=two", "num_dice must be a whole number."),
        ("modifier=1.5", "modifier must be a whole number."),
    ],
)
def test_roll_rejects_bad_input(client, query, message) -> None:
    """Test that each kind of bad input names the problem."""
    page = client.get(f"/roll?submit=submit&{query}")
    assert page.status_code == 400
    assert message in page.text


def test_race_details(client) -> None:
    """Test one race in full."""
    assert visible_text(client.get("/races?submit=submit&race=Elf").text) == (
        "Elf Stats: - Dexterity: +2 - Intelligence: +1 "
        "Traits: - Darkvision - Keen Senses - Fey Ancestry - Trance "
        "Languages: - Common - Elvish Speed : 30"
    )


def test_class_details(client) -> None:
    """Test one class in full."""
    assert visible_text(client.get("/classes?submit=submit&character_class=Wizard").text) == (
        "Wizard Primary Stat: - Intelligence Hit Die : 6 "
        "Skill Proficiencies: - Arcana - History - Insight - Investigation - Medicine - Religion "
        "Saving Throw Proficiencies: - Intelligence - Wisdom"
    )


def test_every_race_and_class_has_a_page(client) -> None:
    """Test each name the forms offer."""
    for race in RACES:
        assert f"<h2>{race}</h2>" in client.get("/races", query_string={"submit": "submit", "race": race}).text
    for name in CLASSES:
        query = {"submit": "submit", "character_class": name}
        assert f"<h2>{name}</h2>" in client.get("/classes", query_string=query).text


@pytest.mark.parametrize("path", ["/roll", "/races", "/classes"])
def test_nothing_is_shown_before_submitting(client, path) -> None:
    """Test that the right-hand panel starts empty."""
    assert visible_text(client.get(path).text) == ""


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("/races?submit=submit&race=Orc", "There is no race with that name."),
        ("/classes?submit=submit&character_class=Accountant", "There is no class with that name."),
        ("/missing", "Not Found"),
    ],
)
def test_unknown_things_are_not_found(client, path, message) -> None:
    """Test that a 404 is a normal page with a message."""
    page = client.get(path)
    assert page.status_code == 404
    assert message in page.text
    assert "Roll Dice" in page.text


def test_table_escapes_names(client) -> None:
    """Test that a name can't add HTML to the table."""
    client.get("/character_sheet", query_string={**MANUAL_ELF, "name": "<script>alert(1)</script>"})
    table = client.get("/table").text
    assert "<script>alert(1)" not in table
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in table
