"""Tests for the rules data."""

import pytest

from dnd.rules import CLASSES, RACES, SKILL_ABILITIES, Ability, Skill


def test_races_are_listed_in_menu_order() -> None:
    """Test that every race is present, in the order the menus show."""
    assert list(RACES) == [
        "Human",
        "Elf",
        "Dwarf",
        "Halfling",
        "Half-Orc",
        "Gnome",
        "Half-Elf",
        "Dragonborn",
        "Tiefling",
    ]


def test_classes_are_listed_in_menu_order() -> None:
    """Test that every class is present, in the order the menus show."""
    assert list(CLASSES) == [
        "Barbarian",
        "Bard",
        "Cleric",
        "Druid",
        "Fighter",
        "Monk",
        "Paladin",
        "Ranger",
        "Rogue",
        "Sorcerer",
        "Warlock",
        "Wizard",
    ]


def test_race_details() -> None:
    """Test the details of one race."""
    elf = RACES["Elf"]
    assert elf.ability_bonuses == {"Dexterity": 2, "Intelligence": 1}
    assert elf.speed == 30
    assert elf.languages == ("Common", "Elvish")
    assert elf.traits == ("Darkvision", "Keen Senses", "Fey Ancestry", "Trance")


def test_human_gets_a_bonus_to_every_ability() -> None:
    """Test the one race whose bonuses are not spelled out."""
    assert RACES["Human"].ability_bonuses == {
        "Strength": 1,
        "Dexterity": 1,
        "Constitution": 1,
        "Intelligence": 1,
        "Wisdom": 1,
        "Charisma": 1,
    }


def test_class_details() -> None:
    """Test the details of one class."""
    monk = CLASSES["Monk"]
    assert monk.hit_die == 8
    assert monk.primary_abilities == ("Dexterity", "Wisdom")
    assert monk.worst_ability == "Intelligence"
    assert monk.saving_throws == ("Strength", "Dexterity")
    assert monk.num_skills == 2
    assert monk.skills == ("Acrobatics", "Athletics", "History", "Insight", "Religion", "Stealth")


@pytest.mark.parametrize("character_class", CLASSES.values(), ids=lambda character_class: character_class.name)
def test_class_data_is_consistent(character_class) -> None:
    """Test that no class repeats an entry or has its worst ability among its best."""
    assert character_class.worst_ability not in character_class.primary_abilities
    assert len(set(character_class.saving_throws)) == 2
    assert len(set(character_class.skills)) == len(character_class.skills)
    assert character_class.num_skills < len(character_class.skills)


def test_races_that_give_skills() -> None:
    """Test Keen Senses and Menacing."""
    assert {name: race.skills for name, race in RACES.items() if race.skills} == {
        "Elf": ("Perception",),
        "Half-Orc": ("Intimidation",),
    }


@pytest.mark.parametrize(
    ("ability", "expected_skills"),
    [
        ("Strength", {"Athletics"}),
        ("Dexterity", {"Acrobatics", "Sleight of Hand", "Stealth"}),
        ("Constitution", set()),
        ("Intelligence", {"Arcana", "History", "Investigation", "Nature", "Religion"}),
        ("Wisdom", {"Animal Handling", "Insight", "Medicine", "Perception", "Survival"}),
        ("Charisma", {"Deception", "Intimidation", "Performance", "Persuasion"}),
    ],
)
def test_skill_abilities(ability, expected_skills) -> None:
    """Test which skills each ability drives."""
    assert {skill for skill, skill_ability in SKILL_ABILITIES.items() if skill_ability == ability} == expected_skills


def test_skills_are_alphabetical_and_complete() -> None:
    """Test the order the character sheet relies on."""
    assert list(SKILL_ABILITIES) == sorted(Skill)
    assert set(SKILL_ABILITIES.values()) <= set(Ability)
