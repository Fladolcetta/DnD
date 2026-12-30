"""Tests for the pages, through Flask's test client and a real database."""

import html
import re
from html.parser import HTMLParser

import pytest
lazy from flask.testing import FlaskClient

from dnd.app import create_app
from dnd.rules import CLASSES, RACES, Ability
from dnd.sheet import CHECKBOX_FIELDS, NUMBER_FIELDS, TEXT_FIELDS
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


def visible_text(page) -> str:
    """Return the text of the right-hand panel, on one line."""
    panel = page.split('<div class="card right">')[1]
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


def test_all_details_section(client) -> None:
    """Test the section under the sheet."""
    client.post("/characters", data=MANUAL_ELF)
    details = client.get("/characters/1").text.split("<summary>")[1]
    text = " ".join(re.sub(r"<[^>]*>", " ", details).split())
    stats = "Stats Charisma 10 (+0) Constitution 10 (+0) Dexterity 12 (+1) Intelligence 11 (+0) Strength 10 (+0) Wisdom 10 (+0)"
    assert text.startswith(
        "All Details ID 1 Name Legolas Race Elf Class Ranger Level 1 HP 10 AC 11 Initiative 1 Proficiency Bonus 2 "
    )
    assert "Trance Proficiencies Animal Handling" in text
    assert f"{stats} Skills Acrobatics +1 " in text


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
    sheet = " ".join(re.sub(r"<[^>]*>", " ", page.split("</form>")[0]).split())
    for expected in (
        "Class &amp; Level Ranger 1 Race Elf",
        "Dexterity +1 12",
        "Proficiency +2 Passive Perception 12",
        "+3 Dexterity (proficient)",
        "+3 Stealth Dex (proficient)",
        "+0 Athletics Str",
        "Armor Class 11 Initiative +1 Speed 30 Maximum HP 10 Total Hit Dice 1d10",
    ):
        assert expected in sheet
    assert "Athletics Str (proficient)" not in sheet  # A Ranger skill that was not chosen
    fields = FieldParser(page).fields
    assert {name: fields[name]["value"] for name in ("name", "current_hp", "temporary_hp", "hit_dice")} == {
        "name": "Legolas",
        "current_hp": "10",
        "temporary_hp": "0",
        "hit_dice": "1",
    }
    assert ">\n- Common\n- Elvish</textarea>" in page


def test_sheet_offers_every_field_that_is_saved(client) -> None:
    """Test that the page and the parser agree on the fields."""
    client.post("/characters", data=MANUAL_ELF)
    fields = FieldParser(client.get("/characters/1").text.split("</form>")[0]).fields
    assert set(fields) == {"name", *NUMBER_FIELDS, *CHECKBOX_FIELDS, *TEXT_FIELDS}


def test_saved_sheet_is_shown_again(client) -> None:
    """Test every field with its own value, including text that looks like HTML."""
    client.post("/characters", data=MANUAL_ELF)
    numbers = {name: str(number) for number, name in enumerate(NUMBER_FIELDS)}
    texts = {name: f'\n</textarea>"<b>{name}' for name in TEXT_FIELDS}
    checkboxes = dict.fromkeys(CHECKBOX_FIELDS, "on")
    response = client.post("/characters/1", data={"name": " Strider ", **numbers, **texts, **checkboxes})
    assert (response.status_code, response.location) == (303, "/characters/1")

    character = load_character(1)
    assert character.name == "Strider"
    assert character.sheet == {**numbers, **texts, **checkboxes}
    assert (character.hp, character.race) == (10, "Elf")

    page = client.get("/characters/1").text
    fields = FieldParser(page).fields
    assert {name: fields[name]["value"] for name in numbers} == numbers
    assert all("checked" in fields[name] for name in checkboxes)
    for name in TEXT_FIELDS:
        shown = fields[name].get("value")
        if shown is None:
            shown = html.unescape(re.search(rf'<textarea id="{name}"[^>]*>\n(.*?)</textarea>', page, re.DOTALL)[1])
        assert shown == texts[name]


def test_blank_and_unchecked_fields_stay_that_way(client) -> None:
    """Test that a cleared field doesn't go back to its first value."""
    client.post("/characters", data=MANUAL_ELF)
    client.post("/characters/1", data={"name": "Legolas", "inspiration": "on"})
    client.post("/characters/1", data={"name": "Legolas"})
    page = client.get("/characters/1").text
    fields = FieldParser(page).fields
    assert fields["current_hp"]["value"] == ""
    assert "checked" not in fields["inspiration"]
    assert "- Elvish</textarea>" not in page


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"name": " "}, "Name is required"),
        ({"name": "Legolas", "gp": "-1"}, "gp must be a whole number between 0 and 1000000."),
        ({"name": "Legolas", "current_hp": "ten"}, "current_hp must be a whole number between 0 and 1000000."),
        ({"name": "Legolas", "bonds": "a" * 10_001}, "bonds must be at most 10000 characters."),
    ],
)
def test_bad_sheet_changes_nothing(client, data, message) -> None:
    """Test that bad input names the problem and saves nothing."""
    client.post("/characters", data=MANUAL_ELF)
    before = load_character(1)
    page = client.post("/characters/1", data=data)
    assert page.status_code == 400
    assert message in page.text
    assert load_character(1) == before


def test_delete_removes_one_character(client) -> None:
    """Test that the others stay."""
    client.post("/characters", data=MANUAL_ELF)
    client.post("/characters", data={**MANUAL_ELF, "name": "Tauriel"})
    response = client.post("/characters/1/delete")
    assert (response.status_code, response.location) == (303, "/characters")
    assert [character.name for character in list_characters()] == ["Tauriel"]
    assert client.get("/characters/1").status_code == 404


def test_characters_are_not_deleted_by_a_link(client) -> None:
    """Test that only a form can delete."""
    client.post("/characters", data=MANUAL_ELF)
    assert client.get("/characters/1/delete").status_code == 405
    assert load_character(1)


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
    assert response.json == {"roll": 10, "modifier": modifier, "total": 10 + modifier}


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
    assert client.post(f"/characters/{char_id}", data={"name": "Nobody"}).status_code == 404
    assert client.post(f"/characters/{char_id}/delete").status_code == 404
    assert client.post(f"/characters/{char_id}/level-up", data={"level": "1"}).status_code == 404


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


@pytest.mark.parametrize("site", ["cross-site", "same-site"])
@pytest.mark.parametrize("path", ["/characters", "/characters/1", "/characters/1/delete", "/characters/1/roll"])
def test_other_sites_can_not_send_forms(client, path, site) -> None:
    """Test every form, including one from another port on this computer."""
    client.post("/characters", data=MANUAL_ELF)
    before = list_characters()
    page = client.post(path, data=MANUAL_ELF, headers={"Sec-Fetch-Site": site})
    assert page.status_code == 403
    assert "Forms can only be sent from this site." in page.text
    assert list_characters() == before


@pytest.mark.parametrize("site", ["same-origin", "none"])
def test_this_site_can_send_forms(client, site) -> None:
    """Test the header browsers send for the app's own forms."""
    assert client.post("/characters", data=MANUAL_ELF, headers={"Sec-Fetch-Site": site}).status_code == 303


def test_other_sites_can_link_here(client) -> None:
    """Test that reading a page is still allowed."""
    assert client.get("/roll", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200


def test_level_up(client) -> None:
    """Test one level, sent twice by a double click."""
    client.post("/characters", data=MANUAL_ELF)
    assert "Level 2 adds 6 HP and a hit die." in client.get("/characters/1").text
    for _ in range(2):
        response = client.post("/characters/1/level-up", data={"level": "1"})
        assert (response.status_code, response.location) == (303, "/characters/1")
    character = load_character(1)
    assert (character.level, character.hp) == (2, 16)


def test_highest_level_has_no_level_up(client) -> None:
    """Test level 20."""
    client.post("/characters", data=MANUAL_ELF)
    for level in range(1, 20):
        client.post("/characters/1/level-up", data={"level": level})
    assert load_character(1).level == 20
    assert "Level Up" not in client.get("/characters/1").text
    page = client.post("/characters/1/level-up", data={"level": "20"})
    assert page.status_code == 400
    assert "Level 20 is the highest level." in page.text
