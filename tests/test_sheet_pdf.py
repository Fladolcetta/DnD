"""Tests for filling in the official sheet, with a stand-in because the real one can't be in this repo."""

from dataclasses import replace
from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject, StreamObject, TextStringObject

from dnd.app import create_app
from dnd.character import Character
from dnd.rules import Ability, Skill
from dnd.sheet import CHECKBOX_FIELDS, NUMBER_FIELDS
from dnd.sheet import TEXT_FIELDS as SHEET_TEXT_FIELDS
from dnd.sheet_pdf import CHECKBOXES, SHEET_PDF, SKILL_CHECKBOXES, TEXT_FIELDS, fill_sheet_pdf, get_field_values
from dnd.storage import load_character, save_character

ELF = Character(
    name="Zoë",
    race="Elf",
    dnd_class="Ranger",
    base_abilities=dict.fromkeys(Ability, 10),
    hp=10,
    skills=(Skill.ANIMAL_HANDLING, Skill.STEALTH, Skill.SURVIVAL),
)
FULL_SHEET = {
    **{name: str(number) for number, name in enumerate(NUMBER_FIELDS, start=1)},
    **{name: f"My {name}" for name in SHEET_TEXT_FIELDS},
    **dict.fromkeys(CHECKBOX_FIELDS, "on"),
}


def write_stand_in(path, values) -> None:
    """Write a two-page PDF with a form field for each value."""
    writer = PdfWriter()
    page = writer.add_blank_page(612, 792)
    writer.add_blank_page(612, 792)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
            NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
        }
    )
    fields = ArrayObject()
    for name, value in values.items():
        field = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Annot"),
                NameObject("/Subtype"): NameObject("/Widget"),
                NameObject("/T"): TextStringObject(name),
                NameObject("/Rect"): ArrayObject(FloatObject(number) for number in (10, 10, 110, 30)),
                NameObject("/FT"): NameObject("/Btn" if value == "/Yes" else "/Tx"),
            }
        )
        if value == "/Yes":
            states = DictionaryObject({NameObject("/Yes"): writer._add_object(StreamObject())})  # noqa: SLF001
            field[NameObject("/AP")] = DictionaryObject({NameObject("/N"): states})
        fields.append(writer._add_object(field))  # noqa: SLF001
    page[NameObject("/Annots")] = fields
    writer.root_object[NameObject("/AcroForm")] = DictionaryObject(
        {
            NameObject("/Fields"): fields,
            NameObject("/DA"): TextStringObject("/Helv 0 Tf 0 g"),
            NameObject("/DR"): DictionaryObject(
                {NameObject("/Font"): DictionaryObject({NameObject("/Helv"): writer._add_object(font)})}  # noqa: SLF001
            ),
        }
    )
    writer.write(path)


def test_every_saved_field_is_printed() -> None:
    """Test that a field added to the sheet can't be forgotten here."""
    assert {*TEXT_FIELDS, *CHECKBOXES, "inspiration"} == set(FULL_SHEET)
    values = get_field_values(replace(ELF, sheet=FULL_SHEET))
    assert {name: values[field] for name, field in TEXT_FIELDS.items()} == {
        name: FULL_SHEET[name] for name in TEXT_FIELDS
    }
    assert {values[field] for field in CHECKBOXES.values()} == {"/Yes"}
    assert values["Inspiration"] == "X"


def test_calculated_values() -> None:
    """Test a level 1 Elf Ranger who never saved the sheet."""
    values = get_field_values(ELF)
    expected = {
        "CharacterName": "Zoë",
        "ClassLevel": "Ranger 1",
        "Race ": "Elf",
        "DEX": "12",
        "DEXmod ": "+1",
        "ST Dexterity": "+3",
        "ST Wisdom": "+0",
        "Stealth ": "+3",
        "Athletics": "+0",
        "ProfBonus": "+2",
        "Passive": "12",
        "AC": "11",
        "Initiative": "+1",
        "Speed": "30",
        "HPMax": "10",
        "HPCurrent": "10",
        "HDTotal": "1d10",
        "HD": "1",
        "ProficienciesLang": "- Common\n- Elvish",
    }
    assert {name: values[name] for name in expected} == expected
    assert {name for name, value in values.items() if value == "/Yes"} == {
        "Check Box 11",  # Strength save
        "Check Box 18",  # Dexterity save
        "Check Box 24",  # Animal Handling
        "Check Box 34",  # Perception
        "Check Box 39",  # Stealth
        "Check Box 40",  # Survival
    }
    assert "Inspiration" not in values
    assert "Background" not in values


def test_skill_checkboxes_cover_every_skill() -> None:
    """Test the order that the checkbox numbers rely on."""
    assert list(SKILL_CHECKBOXES) == sorted(Skill)


def test_filled_pdf_has_one_page_with_the_values(sheet_pdf) -> None:
    """Test the finished file."""
    character = replace(ELF, sheet=FULL_SHEET)
    values = get_field_values(character)
    write_stand_in(sheet_pdf, values)
    reader = PdfReader(BytesIO(fill_sheet_pdf(character)))
    assert len(reader.pages) == 1
    assert {name: field.value for name, field in reader.get_fields().items()} == values


@pytest.mark.parametrize("text", ["🐉", "Дракон", "龍", "a\tb", "(\\)", "word " * 2000, "x" * 10_000])
def test_unusual_text_can_be_printed(sheet_pdf, text) -> None:
    """Test text the PDF's font may not have, and text that is too long for its box."""
    character = replace(ELF, name=text, sheet={"equipment": text, "attack_name_1": text})
    write_stand_in(sheet_pdf, get_field_values(character))
    fields = PdfReader(BytesIO(fill_sheet_pdf(character))).get_fields()
    assert fields["CharacterName"].value == text


@pytest.mark.skipif(not SHEET_PDF.is_file(), reason="Run make sheet-pdf to download the official sheet")
def test_official_sheet_has_every_field() -> None:
    """Test the names against the real file, where it was downloaded."""
    fields = PdfReader(SHEET_PDF).get_fields()
    values = get_field_values(replace(ELF, sheet=FULL_SHEET))
    assert set(values) | set(SKILL_CHECKBOXES.values()) <= set(fields)


def test_print_button_saves_then_shows_the_pdf(sheet_pdf) -> None:
    """Test the button and the page it leads to."""
    client = create_app().test_client()
    save_character(ELF)
    write_stand_in(sheet_pdf, get_field_values(ELF))
    assert 'name="print"' in client.get("/characters/1").text

    response = client.post("/characters/1", data={"name": "Tauriel", "print": "print"})
    assert (response.status_code, response.location) == (303, "/characters/1/print")
    assert "print" not in load_character(1).sheet
    page = client.get("/characters/1/print")
    assert page.mimetype == "application/pdf"
    assert PdfReader(BytesIO(page.data)).get_fields()["CharacterName"].value == "Tauriel"


def test_no_print_button_without_the_official_sheet() -> None:
    """Test the app before make sheet-pdf."""
    client = create_app().test_client()
    save_character(ELF)
    assert 'name="print"' not in client.get("/characters/1").text
    page = client.get("/characters/1/print")
    assert page.status_code == 404
    assert "make sheet-pdf" in page.text
