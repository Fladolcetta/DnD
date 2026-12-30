"""Store characters in SQLite."""

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from dnd.character import Character
from dnd.rules import Ability, Skill

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

# Applied in order. Never edit one that has been merged: add another file instead.
MIGRATIONS = [path.read_text() for path in sorted((Path(__file__).parent / "migrations").glob("*.sql"))]
# The largest integer SQLite can hold; it raises an error for anything above
MAX_ID = 2**63 - 1

DEFAULT_DATABASE = Path(__file__).parent.parent / "instance" / "dnd.sqlite3"

INSERT_CHARACTER = """
    INSERT INTO characters (
        name, race, dnd_class, level, hp, skills, sheet,
        strength, dexterity, constitution, intelligence, wisdom, charisma
    )
    VALUES (
        :name, :race, :dnd_class, :level, :hp, :skills, :sheet,
        :strength, :dexterity, :constitution, :intelligence, :wisdom, :charisma
    )
    RETURNING id
"""


def save_character(character: Character) -> Character:
    """Store a new character and return it with its id."""
    values = {
        "name": character.name,
        "race": character.race,
        "dnd_class": character.dnd_class,
        "level": character.level,
        "hp": character.hp,
        "skills": json.dumps(character.skills),
        "sheet": json.dumps(character.sheet),
        **{ability.lower(): score for ability, score in character.base_abilities.items()},
    }
    with _connect() as connection:
        row = connection.execute(INSERT_CHARACTER, values).fetchone()
    return replace(character, char_id=row["id"])


def load_character(char_id: int) -> Character | None:
    """Return a stored character, or None when the id is unknown."""
    if char_id > MAX_ID:
        return None
    with _connect() as connection:
        row = connection.execute("SELECT * FROM characters WHERE id = ?", (char_id,)).fetchone()
    return _character_from_row(row) if row else None


def update_sheet(char_id: int, name: str, sheet: Mapping[str, str]) -> None:
    """Store a character's name and what the player filled in."""
    with _connect() as connection:
        connection.execute("UPDATE characters SET name = ?, sheet = ? WHERE id = ?", (name, json.dumps(sheet), char_id))


def update_level(character: Character) -> None:
    """Store a character that gained a level, unless another request already did."""
    values = {
        "id": character.char_id,
        "level": character.level,
        "hp": character.hp,
        "sheet": json.dumps(character.sheet),
    }
    with _connect() as connection:
        connection.execute(
            "UPDATE characters SET level = :level, hp = :hp, sheet = :sheet WHERE id = :id AND level = :level - 1",
            values,
        )


def delete_character(char_id: int) -> None:
    """Delete a character for good."""
    with _connect() as connection:
        connection.execute("DELETE FROM characters WHERE id = ?", (char_id,))


def list_characters() -> list[Character]:
    """Return every stored character, oldest first."""
    with _connect() as connection:
        rows = connection.execute("SELECT * FROM characters ORDER BY id").fetchall()
    return [_character_from_row(row) for row in rows]


def _character_from_row(row: sqlite3.Row) -> Character:
    return Character(
        char_id=row["id"],
        name=row["name"],
        race=row["race"],
        dnd_class=row["dnd_class"],
        level=row["level"],
        hp=row["hp"],
        skills=tuple(Skill(skill) for skill in json.loads(row["skills"])),
        sheet=json.loads(row["sheet"]),
        base_abilities={ability: row[ability.lower()] for ability in Ability},
    )


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    """Open the database, creating or updating it if needed. Each statement commits on its own."""
    database = Path(os.environ.get("DND_DATABASE", DEFAULT_DATABASE))
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database, autocommit=True)) as connection:
        connection.row_factory = sqlite3.Row
        if _get_schema_version(connection) < len(MIGRATIONS):
            _migrate(connection)
        yield connection


def _get_schema_version(connection: sqlite3.Connection) -> int:
    return int(connection.execute("PRAGMA user_version").fetchone()[0])


def _migrate(connection: sqlite3.Connection) -> None:
    """Apply the missing migrations, all or none."""
    # Lock first, then read the version again: another worker may have just migrated
    connection.execute("BEGIN IMMEDIATE")
    try:
        for migration in MIGRATIONS[_get_schema_version(connection) :]:
            connection.executescript(migration)
        connection.execute(f"PRAGMA user_version = {len(MIGRATIONS)}")
    except sqlite3.Error:
        connection.execute("ROLLBACK")
        raise
    connection.execute("COMMIT")
