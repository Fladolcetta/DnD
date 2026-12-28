"""Tests for the pages, through Flask's test client and a real database."""

import re
from html.parser import HTMLParser

import pytest
from flask.testing import FlaskClient

from dnd.app import create_app
from dnd.rules import CLASSES, RACES, Ability
from dnd.storage import list_characters, load_character

MANUAL_ELF = {
    "create_type": "manual",
    "name": "Legolas",
    "race": "Elf",
    "character_class": "Ranger",
    "skills": ["Animal Handling", "Stealth", "Survival"],
    **{ability.value: "10" for ability in Ability},
}


@pytest.fixture(name="client")
def fixture_client() -> FlaskClient:
    """Return a client for the app."""
    return create_app().test_client()


@pytest.mark.parametrize("path", ["/roll", "/races", "/classes", "/characters", "/characters/new"])
def test_pages_load(client, path) -> None:
    """Test that every page works with an empty database."""
    assert client.get(path).status_code == 200


def test_home_redirects_to_roll(client) -> None:
    """Test the home page."""
    assert client.get("/").location == "/roll"


def visible_text(html) -> str:
    """Return the text of the right-hand panel, on one line."""
    panel = html.split('<div class="card right">')[1]
    return " ".join(re.sub(r"<[^>]*>", " ", panel).split())


@pytest.mark.parametrize(
    ("modifier", "rolls", "expected"),
    [
        ("1", [20, 5], "Rolling 2d20 + 1 Total Roll with Modifier 26 Individual Rolls 20 5 Critical Success!"),
        ("-3", [1, 5], "Rolling 2d20 - 3 Total Roll with Modifier 3 Individual Rolls 1 5 Critical Fail!"),
        ("", [2, 5], "Rolling 2d20 + 0 Total Roll with Modifier 7 Individual Rolls 2 5"),
    ],
)
def test_roll_shows_the_result(client, monkeypatch, modifier, rolls, expected) -> None:
    """Test the total, each die and the critical messages."""
    monkeypatch.setattr(
        "dnd.routes.roll_dice", lambda num_dice, num_sides: rolls if (num_dice, num_sides) == (2, 20) else []
    )
    page = client.get(f"/roll?submit=submit&num_sides=20&num_dice=2&modifier={modifier}")
    assert visible_text(page.text) == expected


def test_only_a_d20_can_be_critical(client, monkeypatch) -> None:
    """Test the highest and lowest roll of another die."""
    monkeypatch.setattr("dnd.routes.roll_dice", lambda *_: [1, 6])
    assert "Critical" not in client.get("/roll?submit=submit&num_sides=6&num_dice=2").text


@pytest.mark.parametrize(
    ("path", "selected"),
    [
        ("/roll", "6"),
        ("/roll?submit=submit&num_sides=20", "20"),
        ("/races?submit=submit&race=Gnome", "Gnome"),
        ("/classes?submit=submit&character_class=Monk", "Monk"),
    ],
)
def test_forms_keep_the_choice(client, path, selected) -> None:
    """Test that the dropdown still shows what was submitted."""
    assert re.findall(r'<option value="([^"]*)"\s+selected', client.get(path).text) == [selected]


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
        "Elf Stats Dexterity +2 Intelligence +1 "
        "Traits Darkvision Keen Senses Fey Ancestry Trance "
        "Languages Common Elvish Speed 30"
    )


def test_class_details(client) -> None:
    """Test one class in full."""
    assert visible_text(client.get("/classes?submit=submit&character_class=Wizard").text) == (
        "Wizard Primary Stat Intelligence Hit Die 6 "
        "Skills (choose 2) Arcana History Insight Investigation Medicine Religion "
        "Saving Throw Proficiencies Intelligence Wisdom"
    )


def test_every_race_and_class_has_a_page(client) -> None:
    """Test each name the forms offer."""
    for race in RACES:
        assert f"<h2>{race}</h2>" in client.get("/races", query_string={"submit": "submit", "race": race}).text
    for name in CLASSES:
        query = {"submit": "submit", "character_class": name}
        assert f"<h2>{name}</h2>" in client.get("/classes", query_string=query).text


@pytest.mark.parametrize(
    ("path", "hint"),
    [
        ("/roll", "Choose your dice, then roll."),
        ("/races", "Choose a race to see its details."),
        ("/classes", "Choose a class to see its details."),
    ],
)
def test_only_a_hint_is_shown_before_submitting(client, path, hint) -> None:
    """Test the right-hand panel before anything is chosen."""
    assert visible_text(client.get(path).text) == hint


def test_empty_table_links_to_the_create_form(client) -> None:
    """Test the character table before any character is saved."""
    page = client.get("/characters").text
    assert "There are no characters yet." in page
    assert "<table>" not in page


def test_charsheet_form_is_outside_the_modern_styles(client) -> None:
    """Test that nothing around the charsheet form has the class that restyles it."""
    client.post("/characters", data=MANUAL_ELF)
    before_form, after_form = client.get("/characters/1").text.split('<form class="charsheet"')
    assert 'class="ui"' not in before_form
    assert 'class="ui"' in after_form.split("</form>")[1]


def test_sheet_sections(client) -> None:
    """Test the sections under the charsheet form."""
    client.post("/characters", data=MANUAL_ELF)
    page = client.get("/characters/1").text
    text = [" ".join(re.sub(r"<[^>]*>", " ", part).split()) for part in page.split("<summary>")[2:]]
    stats = "Stats Charisma 10 (+0) Constitution 10 (+0) Dexterity 12 (+1) Intelligence 11 (+0) Strength 10 (+0) Wisdom 10 (+0)"
    hp = load_character(1).hp
    assert text[0].startswith(
        f"All Details Name Legolas Race Elf Class Ranger Level 1 HP {hp} AC 11 Initiative 1 Proficiency Bonus 2 "
    )
    assert "Trance Proficiencies Animal Handling" in text[0]
    assert f"{stats} Skills Acrobatics +1 " in text[0]
    assert text[1] == "Character ID 1"
    assert text[2].startswith("Roll Check Stat Check")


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


def test_create_redirects_to_a_sheet_that_stays_the_same(client) -> None:
    """Test creating a character, then loading it again."""
    response = client.post("/characters", data=MANUAL_ELF)
    assert (response.status_code, response.location) == (303, "/characters/1")
    first = client.get("/characters/1")
    assert first.status_code == 200
    assert client.get("/characters/1").text == first.text
    assert len(list_characters()) == 1


def test_create_with_rolled_stats(client) -> None:
    """Test the other creation type, which sends no stats."""
    data = {"create_type": "roll", "name": "Gimli", "race": "Dwarf", "character_class": "Fighter"}
    assert client.post("/characters", data=data).status_code == 303
    (character,) = list_characters()
    assert (character.name, character.race, character.dnd_class) == ("Gimli", "Dwarf", "Fighter")
    assert len(character.skills) == 2


def test_create_form_describes_the_skill_choices(client) -> None:
    """Test the data the form's script reads."""
    page = client.get("/characters/new").text
    assert re.search(r'<option value="Elf"\s+data-skills="Perception"', page)
    assert re.search(r'<option value="Human"\s+data-skills=""', page)
    assert re.search(r'<option value="Bard"\s+data-skills="Acrobatics\|[^"]*\|Survival"\s+data-num-skills="3"', page)
    assert len(re.findall(r'type="checkbox" name="skills"', page)) == 18


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"name": "  "}, "Name is required"),
        ({"race": "Orc"}, "Unknown race: Orc"),
        ({"character_class": ""}, "Unknown class: "),
        ({"skills": []}, "Choose 3 different skills from: Animal Handling, Athletics"),
        ({"skills": ["Juggling"]}, "&#39;Juggling&#39; is not a valid Skill"),
        ({"Wisdom": ""}, "Wisdom must be a whole number."),
        ({"Wisdom": "ten"}, "Wisdom must be a whole number."),
        ({"Wisdom": "21"}, "Stat value for Wisdom must be between 1 and 20"),
    ],
)
def test_create_rejects_bad_input(client, changes, message) -> None:
    """Test that bad input names the problem and saves nothing."""
    page = client.post("/characters", data={**MANUAL_ELF, **changes})
    assert page.status_code == 400
    assert message in page.text
    assert list_characters() == []


class FieldParser(HTMLParser):
    """Collect the attributes of every form field, and what each label points to."""

    def __init__(self, page: str) -> None:
        """Read the page."""
        super().__init__()
        self.fields: dict[str, dict[str, str | None]] = {}
        self.label_targets: list[str] = []
        self.ids: list[str] = []
        self.feed(page)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Store one tag."""
        values = dict(attrs)
        if values.get("id"):
            self.ids.append(values["id"])
        if tag in {"input", "select", "textarea"} and values.get("name"):
            self.fields[values["name"]] = values
        if tag == "label" and values.get("for"):
            self.label_targets.append(values["for"])


def test_every_sheet_label_has_a_field(client) -> None:
    """Test that clicking a label can focus its field."""
    client.post("/characters", data=MANUAL_ELF)
    page = FieldParser(client.get("/characters/1").text)
    assert page.label_targets
    assert set(page.label_targets) <= set(page.ids)
    assert len(page.ids) == len(set(page.ids))


def test_sheet_values(client) -> None:
    """Test the calculated values for a level 1 Elf Ranger with all 10s."""
    client.post("/characters", data=MANUAL_ELF)
    page = client.get("/characters/1").text
    fields = FieldParser(page).fields
    expected = {
        "charname": "Legolas",
        "classlevel": "Ranger 1",
        "race": "Elf",
        "Dexterityscore": "12",
        "Dexteritymod": "+1",
        "Wisdommod": "+0",
        "Dexterity-save": "+3",
        "Stealth": "+3",
        "AnimalHandling": "+2",
        "ac": "11",
        "speed": "30",
        "maxhp": str(load_character(1).hp),
        "totalhd": "1d10",
    }
    assert {name: fields[name]["value"] for name in expected} == expected
    assert "- Common\n- Elvish</textarea>" in page
    checked = {name for name, attributes in fields.items() if "checked" in attributes}
    assert {"Strength-save-prof", "Dexterity-save-prof", "Stealth-prof", "Perception-prof"} <= checked
    assert "Athletics-prof" not in checked  # A Ranger skill that was not chosen


def test_names_are_escaped_everywhere(client) -> None:
    """Test that a name can't add HTML to the sheet or the table."""
    name = """"><script>alert('1')</script>"""
    client.post("/characters", data={**MANUAL_ELF, "name": name})
    assert load_character(1).name == name
    for path in ("/characters/1", "/characters"):
        page = client.get(path).text
        assert "<script>alert" not in page
        assert "&#34;&gt;&lt;script&gt;alert(&#39;1&#39;)&lt;/script&gt;" in page


def test_table_puts_values_under_the_right_headings(client) -> None:
    """Test every column, with a different score for each ability."""
    scores = {"Strength": 11, "Dexterity": 12, "Constitution": 13, "Intelligence": 14, "Wisdom": 15, "Charisma": 16}
    client.post("/characters", data={**MANUAL_ELF, **scores})
    table = client.get("/characters").text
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
    assert 'action="/characters/1"' in table


@pytest.mark.parametrize(
    ("check_type", "check", "modifier"),
    [("skill", "Stealth", 3), ("save", "Dexterity", 3), ("stat", "Dexterity", 1), ("death", "", 0)],
)
def test_roll_check(client, monkeypatch, check_type, check, modifier) -> None:
    """Test each type of check with a roll of 10."""
    monkeypatch.setattr("dnd.character.roll_dice", lambda *_: [10])
    client.post("/characters", data=MANUAL_ELF)
    response = client.post("/characters/1/roll", data={"check_type": check_type, "check": check})
    assert response.json == {"result": 10 + modifier}


@pytest.mark.parametrize(
    "data", [{}, {"check_type": "luck"}, {"check_type": "skill", "check": "Juggling"}, {"check_type": "stat"}]
)
def test_roll_check_rejects_bad_input(client, data) -> None:
    """Test missing and unknown checks."""
    client.post("/characters", data=MANUAL_ELF)
    assert client.post("/characters/1/roll", data=data).status_code == 400


@pytest.mark.parametrize("char_id", ["9", "0", "abc", "-1", "9223372036854775807", "9223372036854775808"])
def test_missing_character_is_not_found(client, char_id) -> None:
    """Test IDs that were never saved, including one too large for SQLite."""
    assert client.get(f"/characters/{char_id}").status_code == 404
    assert client.post(f"/characters/{char_id}/roll", data={"check_type": "death"}).status_code == 404


@pytest.mark.parametrize(
    ("path", "label"),
    [
        ("/roll", "Roll Dice"),
        ("/characters", "Get All Characters"),
        ("/characters/new", "Character Sheet"),
        ("/characters/1", "Character Sheet"),
        ("/missing", None),
    ],
)
def test_navigation_marks_the_current_page(client, path, label) -> None:
    """Test which link is highlighted."""
    client.post("/characters", data=MANUAL_ELF)
    active = re.findall(r'<a href="[^"]*"\s+class="active">(.*?)</a>', client.get(path).text)
    assert active == ([label] if label else [])
