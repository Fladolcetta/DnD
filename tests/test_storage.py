"""Tests for storing characters in a real SQLite file."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
lazy from pathlib import Path

import pytest

from dnd.character import Character
from dnd.rules import CLASSES, RACES, Ability
from dnd.storage import MIGRATIONS, delete_character, list_characters, load_character, save_character, update_level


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


@pytest.mark.parametrize("name", ["Zoë 🐉", "Robert'); DROP TABLE characters;--"])
def test_names_are_stored_unchanged(name) -> None:
    """Test names that need no special handling because values are bound."""
    saved = save_character(Character.create(name, "Elf", "Wizard"))
    assert load_character(saved.char_id).name == name


def test_database_is_created_where_configured(database) -> None:
    """Test that the file and its folder appear on first use."""
    assert not database.parent.exists()
    list_characters()
    assert database.is_file()


@pytest.fixture(name="old_database")
def fixture_old_database(database) -> Path:
    """Return a database from before migrations were numbered, holding a Rogue."""
    database.parent.mkdir()
    with closing(sqlite3.connect(database, autocommit=True)) as connection:
        connection.executescript(MIGRATIONS[0])
        connection.execute("INSERT INTO characters VALUES (1, 'Old', 'Human', 'Rogue', 1, 9, 10, 11, 12, 13, 14, 15)")
    return database


@pytest.mark.usefixtures("old_database")
def test_old_characters_keep_their_values_and_skills() -> None:
    """Test that updating the database changes nothing a player sees."""
    character = load_character(1)
    assert (character.name, character.hp, character.base_abilities["Charisma"]) == ("Old", 9, 15)
    assert set(character.skills) == set(CLASSES["Rogue"].skills)


def test_workers_can_update_the_database_at_the_same_time(old_database) -> None:
    """Test that each migration runs once when several requests arrive together."""
    with ThreadPoolExecutor(8) as executor:
        results = list(executor.map(load_character, [1] * 32))
    assert {character.name for character in results} == {"Old"}
    with closing(sqlite3.connect(old_database)) as connection:
        assert connection.execute("PRAGMA user_version").fetchone() == (len(MIGRATIONS),)


def test_failed_migration_changes_nothing(old_database, monkeypatch) -> None:
    """Test an error after an earlier statement worked."""
    monkeypatch.setattr("dnd.storage.MIGRATIONS", [*MIGRATIONS, "DELETE FROM characters; SELECT * FROM missing;"])
    with pytest.raises(sqlite3.OperationalError, match="missing"):
        list_characters()
    with closing(sqlite3.connect(old_database)) as connection:
        assert connection.execute("PRAGMA user_version").fetchone() == (0,)
        assert connection.execute("SELECT count(*) FROM characters").fetchone() == (1,)


def test_deleted_ids_are_not_used_again(old_database) -> None:
    """Test that an old tab can't save over a new character, even in a migrated database."""
    assert old_database.is_file()
    delete_character(1)
    assert save_character(Character.create("New", "Elf", "Wizard")).char_id == 2


def test_two_requests_can_not_add_the_same_level_twice() -> None:
    """Test two level ups that both read the character at level 1."""
    character = save_character(Character.create("Hero", "Elf", "Wizard"))
    leveled = character.level_up()
    update_level(leveled)
    update_level(replace(leveled, hp=99))
    assert load_character(character.char_id) == leveled
