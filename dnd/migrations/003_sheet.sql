-- Rebuild the table, because AUTOINCREMENT can't be added to an existing one.
-- It stops a new character from getting a deleted one's id, which an old tab could still save to.
CREATE TABLE new_characters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    race TEXT NOT NULL,
    dnd_class TEXT NOT NULL,
    level INTEGER NOT NULL,
    hp INTEGER NOT NULL,
    -- Base scores: the racial bonus is added when a character is read
    strength INTEGER NOT NULL,
    dexterity INTEGER NOT NULL,
    constitution INTEGER NOT NULL,
    intelligence INTEGER NOT NULL,
    wisdom INTEGER NOT NULL,
    charisma INTEGER NOT NULL,
    skills TEXT NOT NULL,
    -- What the player fills in, as a JSON object. See dnd/sheet.py for the fields.
    sheet TEXT NOT NULL
);

INSERT INTO new_characters (
    id, name, race, dnd_class, level, hp,
    strength, dexterity, constitution, intelligence, wisdom, charisma, skills, sheet
)
SELECT
    id, name, race, dnd_class, level, hp,
    strength, dexterity, constitution, intelligence, wisdom, charisma, skills, '{}'
FROM characters;

DROP TABLE characters;
ALTER TABLE new_characters RENAME TO characters;
