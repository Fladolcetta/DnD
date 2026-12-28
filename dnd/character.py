"""Characters: the facts to store, and everything calculated from them."""

import random
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from dnd.dice import SYSTEM_RANDOM, roll_ability_score, roll_dice
from dnd.rules import CLASSES, RACES, SKILL_ABILITIES, Ability, Skill

MIN_BASE_ABILITY = 1
MAX_BASE_ABILITY = 20
MIN_HP = 1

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


@dataclass(frozen=True, kw_only=True)
class Character:
    """A character. The fields are stored; the properties are calculated."""

    name: str
    race: str
    dnd_class: str
    base_abilities: Mapping[Ability, int]
    hp: int
    level: int = 1
    char_id: int | None = None

    @classmethod
    def create(
        cls,
        name: str,
        race: str,
        dnd_class: str,
        base_abilities: Mapping[Ability, int] | None = None,
        rng: random.Random = SYSTEM_RANDOM,
    ) -> Self:
        """Create a level 1 character, rolling HP and any abilities not given."""
        name = name.strip()
        if not name:
            message = "Name is required"
            raise ValueError(message)
        _require_known("race", race, RACES)
        _require_known("class", dnd_class, CLASSES)
        if base_abilities is None:
            base_abilities = _roll_base_abilities(dnd_class, rng)
        _validate_base_abilities(base_abilities)

        constitution = base_abilities[Ability.CONSTITUTION] + RACES[race].ability_bonuses.get(Ability.CONSTITUTION, 0)
        rolled_hp = sum(roll_dice(1, CLASSES[dnd_class].hit_die, rng)) + ability_modifier(constitution)
        return cls(
            name=name,
            race=race,
            dnd_class=dnd_class,
            base_abilities=base_abilities,
            hp=max(MIN_HP, rolled_hp),
        )

    @property
    def stats(self) -> dict[Ability, int]:
        """Ability scores including the racial bonus."""
        bonuses = RACES[self.race].ability_bonuses
        return {ability: self.base_abilities[ability] + bonuses.get(ability, 0) for ability in Ability}

    @property
    def proficiency_bonus(self) -> int:
        """Bonus for proficient skills and saving throws."""
        return 2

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
        return list(CLASSES[self.dnd_class].skills)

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

    def find_modifier_stat(self, ability: Ability) -> int:
        """Return the modifier for one of the character's abilities."""
        return ability_modifier(self.stats[ability])

    def roll_check(self, check_type: str, check: str = "", rng: random.Random = SYSTEM_RANDOM) -> int:
        """Roll a d20 and add the modifier for a stat, skill or save. A death save has none."""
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
        return sum(roll_dice(1, 20, rng)) + modifier

    def _proficiency(self, is_proficient: bool) -> int:  # noqa: FBT001
        return self.proficiency_bonus if is_proficient else 0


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
