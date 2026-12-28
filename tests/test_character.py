"""Tests for creating characters and the values calculated from them."""

import random
from dataclasses import replace

import pytest

from dnd.character import Character, ability_modifier
from dnd.rules import CLASSES, RACES, Ability, Skill

ALL_TENS = dict.fromkeys(Ability, 10)


@pytest.mark.parametrize(
    ("score", "modifier"),
    [(1, -5), (8, -1), (9, -1), (10, 0), (11, 0), (12, 1), (20, 5), (21, 5)],
)
def test_ability_modifier(score, modifier) -> None:
    """Test the modifier rounds down."""
    assert ability_modifier(score) == modifier


def test_elf_wizard_values() -> None:
    """Test every calculated value for a hand-checked character."""
    character = Character(
        name="Elrond",
        race="Elf",
        dnd_class="Wizard",
        base_abilities=dict.fromkeys(Ability, 13),
        hp=5,
        skills=(Skill.ARCANA, Skill.HISTORY),
    )
    assert character.stats == {
        "Strength": 13,
        "Dexterity": 15,
        "Constitution": 13,
        "Intelligence": 14,
        "Wisdom": 13,
        "Charisma": 13,
    }
    assert character.level == 1
    assert character.hit_die == "1d6"
    assert character.proficiency_bonus == 2
    assert character.ac == 12
    assert character.initiative == 2
    assert character.passive_perception == 13  # Proficient as an Elf
    assert character.speed == 30
    assert character.languages == ["Common", "Elvish"]
    assert character.traits == ["Darkvision", "Keen Senses", "Fey Ancestry", "Trance"]
    assert character.all_skills == {
        "Acrobatics": 2,
        "Animal Handling": 1,
        "Arcana": 4,
        "Athletics": 1,
        "Deception": 1,
        "History": 4,
        "Insight": 1,
        "Intimidation": 1,
        "Investigation": 2,
        "Medicine": 1,
        "Nature": 2,
        "Perception": 3,
        "Performance": 1,
        "Persuasion": 1,
        "Religion": 2,
        "Sleight of Hand": 2,
        "Stealth": 2,
        "Survival": 1,
    }
    assert character.saving_throws == {
        "Strength": 1,
        "Dexterity": 2,
        "Constitution": 1,
        "Intelligence": 4,
        "Wisdom": 3,
        "Charisma": 1,
    }


def test_half_orc_barbarian_values() -> None:
    """Test a character with negative modifiers and a proficient Perception."""
    character = Character(
        name="Grog",
        race="Half-Orc",
        dnd_class="Barbarian",
        base_abilities={
            Ability.STRENGTH: 16,
            Ability.DEXTERITY: 12,
            Ability.CONSTITUTION: 14,
            Ability.INTELLIGENCE: 8,
            Ability.WISDOM: 10,
            Ability.CHARISMA: 9,
        },
        hp=14,
        skills=(Skill.ATHLETICS, Skill.PERCEPTION),
    )
    assert character.hit_die == "1d12"
    assert character.ac == 11
    assert character.passive_perception == 12
    assert character.all_skills["Athletics"] == 6
    assert character.all_skills["Nature"] == -1  # A Barbarian skill that was not chosen
    assert character.all_skills["Intimidation"] == 1  # Proficient as a Half-Orc
    assert character.all_skills["Arcana"] == -1
    assert character.saving_throws["Strength"] == 6
    assert character.saving_throws["Constitution"] == 4
    assert character.saving_throws["Charisma"] == -1


@pytest.mark.parametrize("dnd_class", CLASSES)
def test_rolled_abilities_suit_the_class(dnd_class) -> None:
    """Test that the best rolls go to primary abilities and the worst to the weakest."""
    character = Character.create("Hero", "Human", dnd_class, rng=random.Random(3))
    ranked = sorted(character.base_abilities.values(), reverse=True)
    character_class = CLASSES[dnd_class]
    primary = [character.base_abilities[ability] for ability in character_class.primary_abilities]
    assert set(character.base_abilities) == set(Ability)
    assert primary == ranked[: len(primary)]
    assert character.base_abilities[character_class.worst_ability] == ranked[-1]


def test_given_abilities_are_stored_without_the_racial_bonus() -> None:
    """Test that the bonus is only ever calculated."""
    character = Character.create("Hero", "Elf", "Wizard", ALL_TENS)
    assert character.base_abilities == ALL_TENS
    assert character.stats["Dexterity"] == 12


def test_first_level_hp_is_the_whole_hit_die() -> None:
    """Test a Dwarf, whose Constitution of 12 adds 1 to a d10."""
    assert Character.create("Hero", "Dwarf", "Fighter", ALL_TENS).hp == 11


def test_hp_is_never_below_one() -> None:
    """Test the lowest Constitution with the smallest hit die."""
    assert Character.create("Frail", "Elf", "Wizard", {**ALL_TENS, Ability.CONSTITUTION: 1}).hp == 1


@pytest.mark.parametrize("race", RACES)
@pytest.mark.parametrize("dnd_class", CLASSES)
def test_picked_skills_follow_the_rules(race, dnd_class) -> None:
    """Test the number of skills, and that none repeats a skill from the race."""
    character = Character.create("Hero", race, dnd_class)
    assert len(character.skills) == CLASSES[dnd_class].num_skills
    assert set(character.skills) <= set(CLASSES[dnd_class].skills)
    assert not set(character.skills) & set(RACES[race].skills)
    assert set(character.skill_proficiencies) == {*character.skills, *RACES[race].skills}


@pytest.mark.parametrize(
    "skills",
    [
        [],
        [Skill.STEALTH],
        [Skill.STEALTH, Skill.STEALTH],
        [Skill.ATHLETICS, Skill.INSIGHT, Skill.STEALTH],
        [Skill.STEALTH, Skill.ARCANA],
    ],
)
def test_invalid_skill_choices_are_rejected(skills) -> None:
    """Test too few, repeated, too many and another class's skills for a Monk."""
    with pytest.raises(ValueError, match="Choose 2 different skills from: Acrobatics, Athletics"):
        Character.create("Hero", "Human", "Monk", ALL_TENS, skills=skills)


def test_a_skill_from_the_race_can_not_be_chosen_again() -> None:
    """Test Perception, which an Elf already has."""
    with pytest.raises(ValueError, match="Choose 3 different skills"):
        Character.create("Hero", "Elf", "Ranger", ALL_TENS, skills=[Skill.PERCEPTION, Skill.STEALTH, Skill.SURVIVAL])


@pytest.mark.parametrize(
    ("race", "dnd_class", "abilities", "message"),
    [
        ("Orc", "Wizard", ALL_TENS, "Unknown race: Orc"),
        ("Elf", "Accountant", ALL_TENS, "Unknown class: Accountant"),
        ("Elf", "Wizard", {Ability.STRENGTH: 10}, "Missing required stat: Dexterity"),
        ("Elf", "Wizard", {**ALL_TENS, Ability.WISDOM: 0}, "Wisdom must be between 1 and 20"),
        ("Elf", "Wizard", {**ALL_TENS, Ability.WISDOM: 21}, "Wisdom must be between 1 and 20"),
    ],
)
def test_invalid_characters_are_rejected(race, dnd_class, abilities, message) -> None:
    """Test that each kind of bad input names the problem."""
    with pytest.raises(ValueError, match=message):
        Character.create("Hero", race, dnd_class, abilities)


@pytest.mark.parametrize("name", ["", "  \n"])
def test_blank_names_are_rejected(name) -> None:
    """Test that a character needs a name."""
    with pytest.raises(ValueError, match="Name is required"):
        Character.create(name, "Elf", "Wizard")


def test_spaces_around_a_name_are_removed() -> None:
    """Test the name that is stored."""
    assert Character.create(" Hero ", "Elf", "Wizard").name == "Hero"


@pytest.mark.parametrize(
    ("check_type", "check", "modifier"),
    [("stat", "Dexterity", 2), ("skill", "Arcana", 4), ("save", "Wisdom", 3), ("death", "", 0)],
)
def test_roll_check_adds_the_right_modifier(check_type, check, modifier) -> None:
    """Test each check type covers a d20 plus its modifier."""
    character = Character(
        name="Elrond",
        race="Elf",
        dnd_class="Wizard",
        base_abilities=dict.fromkeys(Ability, 13),
        hp=5,
        skills=(Skill.ARCANA, Skill.HISTORY),
    )
    rng = random.Random(1)
    results = {character.roll_check(check_type, check, rng).total for _ in range(1000)}
    assert results == set(range(1 + modifier, 21 + modifier))


def test_every_race_and_class_can_be_created() -> None:
    """Test that no combination breaks a calculated value."""
    for race in RACES:
        for dnd_class in CLASSES:
            character = Character.create("Hero", race, dnd_class)
            assert len(character.all_skills) == 18
            assert len(character.saving_throws) == 6


@pytest.mark.parametrize(
    ("level", "bonus"), [(1, 2), (4, 2), (5, 3), (8, 3), (9, 4), (12, 4), (13, 5), (16, 5), (17, 6), (20, 6)]
)
def test_proficiency_bonus_grows_with_level(level, bonus) -> None:
    """Test both ends of every step."""
    assert replace(Character.create("Hero", "Elf", "Wizard"), level=level).proficiency_bonus == bonus


def test_level_up_adds_average_hp_and_a_hit_die() -> None:
    """Test a Dwarf Fighter, who gains 6 for the d10 and 1 for Constitution."""
    character = Character.create("Hero", "Dwarf", "Fighter", ALL_TENS)
    leveled = character.level_up()
    assert leveled == replace(character, level=2, hp=18)
    assert leveled.hit_die == "2d10"


def test_level_up_always_adds_hp() -> None:
    """Test the lowest Constitution with the smallest hit die."""
    assert Character.create("Frail", "Elf", "Wizard", {**ALL_TENS, Ability.CONSTITUTION: 1}).level_up().hp == 2


@pytest.mark.parametrize(
    ("sheet", "leveled_sheet"),
    [
        ({"current_hp": "3", "hit_dice": "0", "gp": "5"}, {"current_hp": "10", "hit_dice": "1", "gp": "5"}),
        ({"current_hp": "", "hit_dice": ""}, {"current_hp": "", "hit_dice": ""}),
    ],
)
def test_level_up_raises_saved_hp_and_hit_dice(sheet, leveled_sheet) -> None:
    """Test a hurt character, and fields the player cleared."""
    character = replace(Character.create("Hero", "Dwarf", "Fighter", ALL_TENS), sheet=sheet)
    assert character.level_up().sheet == leveled_sheet
    assert character.sheet == sheet


def test_level_up_stops_at_the_highest_level() -> None:
    """Test level 20."""
    with pytest.raises(ValueError, match="Level 20 is the highest level"):
        replace(Character.create("Hero", "Elf", "Wizard"), level=20).level_up()
