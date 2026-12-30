"""Dungeons and Dragons rules as data: abilities, skills, races and classes."""

from dataclasses import dataclass
from enum import StrEnum
lazy from collections.abc import Mapping


class Ability(StrEnum):
    """The six ability scores, in the order the pages list them."""

    STRENGTH = "Strength"
    DEXTERITY = "Dexterity"
    CONSTITUTION = "Constitution"
    WISDOM = "Wisdom"
    INTELLIGENCE = "Intelligence"
    CHARISMA = "Charisma"


class Skill(StrEnum):
    """The skills, in the alphabetical order the character sheet lists them."""

    ACROBATICS = "Acrobatics"
    ANIMAL_HANDLING = "Animal Handling"
    ARCANA = "Arcana"
    ATHLETICS = "Athletics"
    DECEPTION = "Deception"
    HISTORY = "History"
    INSIGHT = "Insight"
    INTIMIDATION = "Intimidation"
    INVESTIGATION = "Investigation"
    MEDICINE = "Medicine"
    NATURE = "Nature"
    PERCEPTION = "Perception"
    PERFORMANCE = "Performance"
    PERSUASION = "Persuasion"
    RELIGION = "Religion"
    SLEIGHT_OF_HAND = "Sleight of Hand"
    STEALTH = "Stealth"
    SURVIVAL = "Survival"


SKILL_ABILITIES: Mapping[Skill, Ability] = {
    Skill.ACROBATICS: Ability.DEXTERITY,
    Skill.ANIMAL_HANDLING: Ability.WISDOM,
    Skill.ARCANA: Ability.INTELLIGENCE,
    Skill.ATHLETICS: Ability.STRENGTH,
    Skill.DECEPTION: Ability.CHARISMA,
    Skill.HISTORY: Ability.INTELLIGENCE,
    Skill.INSIGHT: Ability.WISDOM,
    Skill.INTIMIDATION: Ability.CHARISMA,
    Skill.INVESTIGATION: Ability.INTELLIGENCE,
    Skill.MEDICINE: Ability.WISDOM,
    Skill.NATURE: Ability.INTELLIGENCE,
    Skill.PERCEPTION: Ability.WISDOM,
    Skill.PERFORMANCE: Ability.CHARISMA,
    Skill.PERSUASION: Ability.CHARISMA,
    Skill.RELIGION: Ability.INTELLIGENCE,
    Skill.SLEIGHT_OF_HAND: Ability.DEXTERITY,
    Skill.STEALTH: Ability.DEXTERITY,
    Skill.SURVIVAL: Ability.WISDOM,
}


@dataclass(frozen=True)
class Race:
    """A playable race."""

    name: str
    ability_bonuses: Mapping[Ability, int]
    speed: int
    languages: tuple[str, ...]
    traits: tuple[str, ...]
    skills: tuple[Skill, ...] = ()


@dataclass(frozen=True)
class CharacterClass:
    """A playable class."""

    name: str
    hit_die: int
    primary_abilities: tuple[Ability, ...]
    worst_ability: Ability
    saving_throws: tuple[Ability, ...]
    num_skills: int
    skills: tuple[Skill, ...]


RACES: Mapping[str, Race] = {
    race.name: race
    for race in (
        Race(
            name="Human",
            ability_bonuses=dict.fromkeys(Ability, 1),
            speed=30,
            languages=("Common",),
            traits=("None",),
        ),
        Race(
            name="Elf",
            ability_bonuses={Ability.DEXTERITY: 2, Ability.INTELLIGENCE: 1},
            speed=30,
            languages=("Common", "Elvish"),
            traits=("Darkvision", "Keen Senses", "Fey Ancestry", "Trance"),
            skills=(Skill.PERCEPTION,),
        ),
        Race(
            name="Dwarf",
            ability_bonuses={Ability.CONSTITUTION: 2, Ability.WISDOM: 1},
            speed=25,
            languages=("Common", "Dwarvish"),
            traits=("Darkvision", "Dwarven Resilience", "Dwarven Combat Training", "Stonecunning"),
        ),
        Race(
            name="Halfling",
            ability_bonuses={Ability.DEXTERITY: 2, Ability.CHARISMA: 1},
            speed=25,
            languages=("Common", "Halfling"),
            traits=("Lucky", "Brave", "Halfling Nimbleness"),
        ),
        Race(
            name="Half-Orc",
            ability_bonuses={Ability.STRENGTH: 2, Ability.CONSTITUTION: 1},
            speed=30,
            languages=("Common", "Orc"),
            traits=("Darkvision", "Menacing", "Relentless Endurance", "Savage Attacks"),
            skills=(Skill.INTIMIDATION,),
        ),
        Race(
            name="Gnome",
            ability_bonuses={Ability.INTELLIGENCE: 2, Ability.CONSTITUTION: 1},
            speed=25,
            languages=("Common", "Gnomish"),
            traits=("Darkvision", "Gnome Cunning"),
        ),
        Race(
            name="Half-Elf",
            ability_bonuses={Ability.CHARISMA: 2, Ability.CONSTITUTION: 1, Ability.WISDOM: 1},
            speed=30,
            languages=("Common", "Elvish"),
            traits=("Darkvision", "Fey Ancestry", "Skill Versatility"),
        ),
        Race(
            name="Dragonborn",
            ability_bonuses={Ability.STRENGTH: 2, Ability.CHARISMA: 1},
            speed=30,
            languages=("Common", "Draconic"),
            traits=("Draconic Ancestry", "Breath Weapon", "Damage Resistance"),
        ),
        Race(
            name="Tiefling",
            ability_bonuses={Ability.INTELLIGENCE: 1, Ability.CHARISMA: 2},
            speed=30,
            languages=("Common", "Infernal"),
            traits=("Darkvision", "Hellish Resistance", "Infernal Legacy"),
        ),
    )
}


CLASSES: Mapping[str, CharacterClass] = {
    character_class.name: character_class
    for character_class in (
        CharacterClass(
            name="Barbarian",
            hit_die=12,
            primary_abilities=(Ability.STRENGTH,),
            worst_ability=Ability.INTELLIGENCE,
            saving_throws=(Ability.STRENGTH, Ability.CONSTITUTION),
            num_skills=2,
            skills=(
                Skill.ANIMAL_HANDLING,
                Skill.ATHLETICS,
                Skill.INTIMIDATION,
                Skill.NATURE,
                Skill.PERCEPTION,
                Skill.SURVIVAL,
            ),
        ),
        CharacterClass(
            name="Bard",
            hit_die=8,
            primary_abilities=(Ability.CHARISMA,),
            worst_ability=Ability.STRENGTH,
            saving_throws=(Ability.DEXTERITY, Ability.CHARISMA),
            num_skills=3,
            skills=tuple(Skill),
        ),
        CharacterClass(
            name="Cleric",
            hit_die=8,
            primary_abilities=(Ability.WISDOM,),
            worst_ability=Ability.STRENGTH,
            saving_throws=(Ability.WISDOM, Ability.CHARISMA),
            num_skills=2,
            skills=(Skill.HISTORY, Skill.INSIGHT, Skill.MEDICINE, Skill.PERSUASION, Skill.RELIGION),
        ),
        CharacterClass(
            name="Druid",
            hit_die=8,
            primary_abilities=(Ability.WISDOM,),
            worst_ability=Ability.STRENGTH,
            saving_throws=(Ability.INTELLIGENCE, Ability.WISDOM),
            num_skills=2,
            skills=(
                Skill.ARCANA,
                Skill.ANIMAL_HANDLING,
                Skill.INSIGHT,
                Skill.MEDICINE,
                Skill.NATURE,
                Skill.PERCEPTION,
                Skill.RELIGION,
                Skill.SURVIVAL,
            ),
        ),
        CharacterClass(
            name="Fighter",
            hit_die=10,
            primary_abilities=(Ability.STRENGTH, Ability.DEXTERITY),
            worst_ability=Ability.INTELLIGENCE,
            saving_throws=(Ability.STRENGTH, Ability.CONSTITUTION),
            num_skills=2,
            skills=(
                Skill.ACROBATICS,
                Skill.ANIMAL_HANDLING,
                Skill.ATHLETICS,
                Skill.HISTORY,
                Skill.INSIGHT,
                Skill.INTIMIDATION,
                Skill.PERCEPTION,
                Skill.SURVIVAL,
            ),
        ),
        CharacterClass(
            name="Monk",
            hit_die=8,
            primary_abilities=(Ability.DEXTERITY, Ability.WISDOM),
            worst_ability=Ability.INTELLIGENCE,
            saving_throws=(Ability.STRENGTH, Ability.DEXTERITY),
            num_skills=2,
            skills=(
                Skill.ACROBATICS,
                Skill.ATHLETICS,
                Skill.HISTORY,
                Skill.INSIGHT,
                Skill.RELIGION,
                Skill.STEALTH,
            ),
        ),
        CharacterClass(
            name="Paladin",
            hit_die=10,
            primary_abilities=(Ability.STRENGTH, Ability.CHARISMA),
            worst_ability=Ability.INTELLIGENCE,
            saving_throws=(Ability.WISDOM, Ability.CHARISMA),
            num_skills=2,
            skills=(
                Skill.ATHLETICS,
                Skill.INSIGHT,
                Skill.INTIMIDATION,
                Skill.MEDICINE,
                Skill.PERSUASION,
                Skill.RELIGION,
            ),
        ),
        CharacterClass(
            name="Ranger",
            hit_die=10,
            primary_abilities=(Ability.DEXTERITY, Ability.WISDOM),
            worst_ability=Ability.INTELLIGENCE,
            saving_throws=(Ability.STRENGTH, Ability.DEXTERITY),
            num_skills=3,
            skills=(
                Skill.ANIMAL_HANDLING,
                Skill.ATHLETICS,
                Skill.INSIGHT,
                Skill.INVESTIGATION,
                Skill.NATURE,
                Skill.PERCEPTION,
                Skill.STEALTH,
                Skill.SURVIVAL,
            ),
        ),
        CharacterClass(
            name="Rogue",
            hit_die=8,
            primary_abilities=(Ability.DEXTERITY,),
            worst_ability=Ability.STRENGTH,
            saving_throws=(Ability.DEXTERITY, Ability.INTELLIGENCE),
            num_skills=4,
            skills=(
                Skill.ACROBATICS,
                Skill.ATHLETICS,
                Skill.DECEPTION,
                Skill.INSIGHT,
                Skill.INTIMIDATION,
                Skill.INVESTIGATION,
                Skill.PERCEPTION,
                Skill.PERFORMANCE,
                Skill.PERSUASION,
                Skill.SLEIGHT_OF_HAND,
                Skill.STEALTH,
            ),
        ),
        CharacterClass(
            name="Sorcerer",
            hit_die=6,
            primary_abilities=(Ability.CHARISMA,),
            worst_ability=Ability.STRENGTH,
            saving_throws=(Ability.CONSTITUTION, Ability.CHARISMA),
            num_skills=2,
            skills=(
                Skill.ARCANA,
                Skill.DECEPTION,
                Skill.INSIGHT,
                Skill.INTIMIDATION,
                Skill.PERSUASION,
                Skill.RELIGION,
            ),
        ),
        CharacterClass(
            name="Warlock",
            hit_die=8,
            primary_abilities=(Ability.CHARISMA,),
            worst_ability=Ability.STRENGTH,
            saving_throws=(Ability.WISDOM, Ability.CHARISMA),
            num_skills=2,
            skills=(
                Skill.ARCANA,
                Skill.DECEPTION,
                Skill.HISTORY,
                Skill.INTIMIDATION,
                Skill.INVESTIGATION,
                Skill.NATURE,
                Skill.RELIGION,
            ),
        ),
        CharacterClass(
            name="Wizard",
            hit_die=6,
            primary_abilities=(Ability.INTELLIGENCE,),
            worst_ability=Ability.STRENGTH,
            saving_throws=(Ability.INTELLIGENCE, Ability.WISDOM),
            num_skills=2,
            skills=(
                Skill.ARCANA,
                Skill.HISTORY,
                Skill.INSIGHT,
                Skill.INVESTIGATION,
                Skill.MEDICINE,
                Skill.RELIGION,
            ),
        ),
    )
}
