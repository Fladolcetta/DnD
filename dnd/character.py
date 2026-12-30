"""Characters: the facts to store, and everything calculated from them."""

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Self
lazy import random

from dnd.dice import SYSTEM_RANDOM, roll_ability_score, roll_dice
from dnd.rules import CLASSES, RACES, SKILL_ABILITIES, Ability, Skill

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

MIN_BASE_ABILITY = 1
MAX_BASE_ABILITY = 20
MIN_HP = 1
MAX_LEVEL = 20

# Rolls left over after the class's best and worst abilities go to these, highest first
LEFTOVER_ROLL_ORDER = (
    Ability.CONSTITUTION,
    Ability.DEXTERITY,
    Ability.STRENGTH,
    Ability.WISDOM,
    Ability.INTELLIGENCE,
    Ability.CHARISMA,
)


def ability_modifier(score: int) -> int:
    """Return the modifier for an ability score."""
    return (score - 10) // 2


@dataclass(frozen=True)
class CheckResult:
    """A d20 roll and what is added to it."""

    roll: int
    modifier: int

    @property
    def total(self) -> int:
        """The roll plus the modifier."""
        return self.roll + self.modifier


@dataclass(frozen=True, kw_only=True)
class Character:
    """A character. The fields are stored; the properties are calculated."""

    name: str
    race: str
    dnd_class: str
    base_abilities: Mapping[Ability, int]
    hp: int
    skills: tuple[Skill, ...]
    sheet: Mapping[str, str] = field(default_factory=dict)
    level: int = 1
    char_id: int | None = None

    @classmethod
    def create(  # noqa: PLR0913
        cls,
        name: str,
        race: str,
        dnd_class: str,
        base_abilities: Mapping[Ability, int] | None = None,
        *,
        skills: Collection[Skill] | None = None,
        rng: random.Random = SYSTEM_RANDOM,
    ) -> Self:
        """Create a level 1 character, rolling the abilities and picking the skills if not given."""
        name = parse_name(name)
        _require_known("race", race, RACES)
        _require_known("class", dnd_class, CLASSES)
        if base_abilities is None:
            base_abilities = _roll_base_abilities(dnd_class, rng)
        _validate_base_abilities(base_abilities)
        skill_options = _get_skill_options(race, dnd_class)
        if skills is None:
            skills = rng.sample(skill_options, CLASSES[dnd_class].num_skills)
        _validate_skills(skills, skill_options, CLASSES[dnd_class].num_skills)

        constitution = base_abilities[Ability.CONSTITUTION] + RACES[race].ability_bonuses.get(Ability.CONSTITUTION, 0)
        return cls(
            name=name,
            race=race,
            dnd_class=dnd_class,
            base_abilities=base_abilities,
            hp=max(MIN_HP, CLASSES[dnd_class].hit_die + ability_modifier(constitution)),
            skills=tuple(sorted(skills)),
        )

    @property
    def stats(self) -> dict[Ability, int]:
        """Ability scores including the racial bonus."""
        bonuses = RACES[self.race].ability_bonuses
        return {ability: self.base_abilities[ability] + bonuses.get(ability, 0) for ability in Ability}

    @property
    def proficiency_bonus(self) -> int:
        """Bonus for proficient skills and saving throws."""
        return 2 + (self.level - 1) // 4

    @property
    def speed(self) -> int:
        """Walking speed in feet."""
        return RACES[self.race].speed

    @property
    def languages(self) -> list[str]:
        """Languages known."""
        return list(RACES[self.race].languages)

    @property
    def traits(self) -> list[str]:
        """Racial traits."""
        return list(RACES[self.race].traits)

    @property
    def hit_die(self) -> str:
        """Hit dice, such as 1d8."""
        return f"{self.level}d{CLASSES[self.dnd_class].hit_die}"

    @property
    def skill_proficiencies(self) -> list[Skill]:
        """Skills that get the proficiency bonus."""
        return sorted({*self.skills, *RACES[self.race].skills})

    @property
    def save_proficiencies(self) -> list[Ability]:
        """Saving throws that get the proficiency bonus."""
        return list(CLASSES[self.dnd_class].saving_throws)

    @property
    def all_skills(self) -> dict[Skill, int]:
        """Modifier for every skill."""
        return {
            skill: self.find_modifier_stat(ability) + self._proficiency(skill in self.skill_proficiencies)
            for skill, ability in SKILL_ABILITIES.items()
        }

    @property
    def saving_throws(self) -> dict[Ability, int]:
        """Modifier for every saving throw."""
        return {
            ability: self.find_modifier_stat(ability) + self._proficiency(ability in self.save_proficiencies)
            for ability in Ability
        }

    @property
    def ac(self) -> int:
        """Armor class without armor."""
        return 10 + self.find_modifier_stat(Ability.DEXTERITY)

    @property
    def initiative(self) -> int:
        """Initiative modifier."""
        return self.find_modifier_stat(Ability.DEXTERITY)

    @property
    def passive_perception(self) -> int:
        """Passive perception score."""
        return 10 + self.all_skills[Skill.PERCEPTION]

    @property
    def filled_sheet(self) -> dict[str, str]:
        """What the player saved, with a starting value for each field that was never saved."""
        return {
            "current_hp": str(self.hp),
            "temporary_hp": "0",
            "hit_dice": str(self.level),
            "features": "- " + "\n- ".join(self.traits),
            "proficiencies": "- " + "\n- ".join(self.languages),
            **self.sheet,
        }

    @property
    def next_level_hp(self) -> int:
        """HP gained at the next level: the hit die's average, rounded up, plus Constitution."""
        average_roll = CLASSES[self.dnd_class].hit_die // 2 + 1
        return max(MIN_HP, average_roll + self.find_modifier_stat(Ability.CONSTITUTION))

    def level_up(self) -> Self:
        """Return the character one level higher, with the new HP and hit die ready to use."""
        if self.level >= MAX_LEVEL:
            message = f"Level {MAX_LEVEL} is the highest level."
            raise ValueError(message)
        sheet = dict(self.sheet)
        for name, gain in (("current_hp", self.next_level_hp), ("hit_dice", 1)):
            # A field that was never saved already follows the maximum
            if sheet.get(name):
                sheet[name] = str(int(sheet[name]) + gain)
        return replace(self, level=self.level + 1, hp=self.hp + self.next_level_hp, sheet=sheet)

    def find_modifier_stat(self, ability: Ability) -> int:
        """Return the modifier for one of the character's abilities."""
        return ability_modifier(self.stats[ability])

    def roll_check(self, check_type: str, check: str = "", rng: random.Random = SYSTEM_RANDOM) -> CheckResult:
        """Roll a d20 and find the modifier for a stat, skill or save. A death save has none."""
        modifier = 0
        if check_type == "stat":
            modifier = self.find_modifier_stat(Ability(check))
        elif check_type == "skill":
            modifier = self.all_skills[Skill(check)]
        elif check_type == "save":
            modifier = self.saving_throws[Ability(check)]
        elif check_type != "death":
            message = f"Unknown check type: {check_type}"
            raise ValueError(message)
        return CheckResult(roll=sum(roll_dice(1, 20, rng)), modifier=modifier)

    def _proficiency(self, is_proficient: bool) -> int:  # noqa: FBT001
        return self.proficiency_bonus if is_proficient else 0


def parse_name(name: str) -> str:
    """Return a name without the spaces around it, or raise ValueError if nothing is left."""
    name = name.strip()
    if not name:
        message = "Name is required"
        raise ValueError(message)
    return name


def _require_known(label: str, value: str, known: Mapping[str, object]) -> None:
    if value not in known:
        message = f"Unknown {label}: {value}"
        raise ValueError(message)


def _validate_base_abilities(base_abilities: Mapping[Ability, int]) -> None:
    for ability in Ability:
        if ability not in base_abilities:
            message = f"Missing required stat: {ability}"
            raise ValueError(message)
        if not MIN_BASE_ABILITY <= base_abilities[ability] <= MAX_BASE_ABILITY:
            message = f"Stat value for {ability} must be between {MIN_BASE_ABILITY} and {MAX_BASE_ABILITY}"
            raise ValueError(message)


def _get_skill_options(race: str, dnd_class: str) -> list[Skill]:
    """Return the class skills to choose from, without those the race already gives."""
    return [skill for skill in CLASSES[dnd_class].skills if skill not in RACES[race].skills]


def _validate_skills(skills: Collection[Skill], options: Collection[Skill], num_skills: int) -> None:
    is_valid_choice = len(skills) == len(set(skills)) == num_skills and set(skills) <= set(options)
    if not is_valid_choice:
        message = f"Choose {num_skills} different skills from: {', '.join(options)}"
        raise ValueError(message)


def _roll_base_abilities(dnd_class: str, rng: random.Random) -> dict[Ability, int]:
    """Give the best rolls to the class's primary abilities and the worst to its weakest."""
    rolls = sorted((roll_ability_score(rng) for _ in Ability), reverse=True)
    character_class = CLASSES[dnd_class]
    base_abilities = {ability: rolls.pop(0) for ability in character_class.primary_abilities}
    base_abilities[character_class.worst_ability] = rolls.pop()
    for ability in LEFTOVER_ROLL_ORDER:
        if ability not in base_abilities:
            base_abilities[ability] = rolls.pop(0)
    return base_abilities
