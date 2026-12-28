"""Tests for storing characters in a real SQLite file."""

from dataclasses import replace

import pytest

from dnd.character import Character
from dnd.rules import CLASSES, RACES, Ability
from dnd.storage import list_characters, load_character, save_character


@pytest.mark.parametrize("race", RACES)
def test_loading_returns_the_saved_character(race) -> None:
    """Test that nothing changes on a round trip, for every class of each race."""
    for dnd_class in CLASSES:
        created = Character.create("Hero", race, dnd_class)
        saved = save_character(created)
        assert saved.char_id is not None
        assert saved == replace(created, char_id=saved.char_id)
        assert load_character(saved.char_id) == saved


def test_repeated_loads_do_not_change_a_character() -> None:
    """Test the highest scores, which used to fail to load at all."""
    saved = save_character(Character.create("Max", "Human", "Fighter", dict.fromkeys(Ability, 20)))
    for _ in range(5):
        loaded = load_character(saved.char_id)
        assert loaded == saved
        assert set(loaded.stats.values()) == {21}


def test_each_ability_is_stored_in_its_own_column() -> None:
    """Test six different scores, so a mix-up would show."""
    abilities = {ability: score for score, ability in enumerate(Ability, start=10)}
    saved = save_character(Character.create("Mix", "Elf", "Bard", abilities))
    assert load_character(saved.char_id).base_abilities == abilities


def test_unknown_character_is_none() -> None:
    """Test an id that was never saved."""
    assert load_character(1) is None


def test_list_characters_oldest_first() -> None:
    """Test the list, starting from an empty database."""
    assert list_characters() == []
    first = save_character(Character.create("First", "Elf", "Wizard"))
    second = save_character(Character.create("Second", "Dwarf", "Cleric"))
    assert list_characters() == [first, second]


@pytest.mark.parametrize("name", ["", "Zoë 🐉", "Robert'); DROP TABLE characters;--"])
def test_names_are_stored_unchanged(name) -> None:
    """Test names that need no special handling because values are bound."""
    saved = save_character(Character.create(name, "Elf", "Wizard"))
    assert load_character(saved.char_id).name == name


def test_database_is_created_where_configured(database) -> None:
    """Test that the file and its folder appear on first use."""
    assert not database.parent.exists()
    list_characters()
    assert database.is_file()
