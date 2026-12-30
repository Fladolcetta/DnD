"""Fill in the official 5e character sheet, which is copyrighted and so isn't in this repo."""

from io import BytesIO
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import NameObject, TextStringObject

from dnd.rules import Ability, Skill
lazy from dnd.character import Character

SHEET_PDF = Path(__file__).parent.parent / "instance" / "5E_CharacterSheet_Fillable.pdf"

# The names below are the PDF's own, including the stray spaces
MODIFIER_FIELDS = {
    Ability.STRENGTH: "STRmod",
    Ability.DEXTERITY: "DEXmod ",
    Ability.CONSTITUTION: "CONmod",
    Ability.INTELLIGENCE: "INTmod",
    Ability.WISDOM: "WISmod",
    Ability.CHARISMA: "CHamod",
}
SAVE_CHECKBOXES = {
    Ability.STRENGTH: "Check Box 11",
    Ability.DEXTERITY: "Check Box 18",
    Ability.CONSTITUTION: "Check Box 19",
    Ability.INTELLIGENCE: "Check Box 20",
    Ability.WISDOM: "Check Box 21",
    Ability.CHARISMA: "Check Box 22",
}
SKILL_FIELDS = {
    Skill.ACROBATICS: "Acrobatics",
    Skill.ANIMAL_HANDLING: "Animal",
    Skill.ARCANA: "Arcana",
    Skill.ATHLETICS: "Athletics",
    Skill.DECEPTION: "Deception ",
    Skill.HISTORY: "History ",
    Skill.INSIGHT: "Insight",
    Skill.INTIMIDATION: "Intimidation",
    Skill.INVESTIGATION: "Investigation ",
    Skill.MEDICINE: "Medicine",
    Skill.NATURE: "Nature",
    Skill.PERCEPTION: "Perception ",
    Skill.PERFORMANCE: "Performance",
    Skill.PERSUASION: "Persuasion",
    Skill.RELIGION: "Religion",
    Skill.SLEIGHT_OF_HAND: "SleightofHand",
    Skill.STEALTH: "Stealth ",
    Skill.SURVIVAL: "Survival",
}
# The skill checkboxes are numbered from 23, in the same alphabetical order
SKILL_CHECKBOXES = {skill: f"Check Box {number}" for number, skill in enumerate(SKILL_FIELDS, start=23)}
TEXT_FIELDS = {
    "background": "Background",
    "player_name": "PlayerName",
    "alignment": "Alignment",
    "experience": "XP",
    "current_hp": "HPCurrent",
    "temporary_hp": "HPTemp",
    "hit_dice": "HD",
    "cp": "CP",
    "sp": "SP",
    "ep": "EP",
    "gp": "GP",
    "pp": "PP",
    "attack_name_1": "Wpn Name",
    "attack_bonus_1": "Wpn1 AtkBonus",
    "attack_damage_1": "Wpn1 Damage",
    "attack_name_2": "Wpn Name 2",
    "attack_bonus_2": "Wpn2 AtkBonus ",
    "attack_damage_2": "Wpn2 Damage ",
    "attack_name_3": "Wpn Name 3",
    "attack_bonus_3": "Wpn3 AtkBonus  ",
    "attack_damage_3": "Wpn3 Damage ",
    "attack_notes": "AttacksSpellcasting",
    "equipment": "Equipment",
    "personality": "PersonalityTraits ",
    "ideals": "Ideals",
    "bonds": "Bonds",
    "flaws": "Flaws",
    "features": "Features and Traits",
    "proficiencies": "ProficienciesLang",
}
CHECKBOXES = {
    "death_success_1": "Check Box 12",
    "death_success_2": "Check Box 13",
    "death_success_3": "Check Box 14",
    "death_failure_1": "Check Box 15",
    "death_failure_2": "Check Box 16",
    "death_failure_3": "Check Box 17",
}


def get_field_values(character: Character) -> dict[str, str]:
    """Return the value for each PDF field, leaving out the empty ones."""
    sheet = character.filled_sheet
    values = {
        "CharacterName": character.name,
        "ClassLevel": f"{character.dnd_class} {character.level}",
        "Race ": character.race,
        "Inspiration": "X" if "inspiration" in sheet else "",
        "ProfBonus": f"{character.proficiency_bonus:+d}",
        "Passive": str(character.passive_perception),
        "AC": str(character.ac),
        "Initiative": f"{character.initiative:+d}",
        "Speed": str(character.speed),
        "HPMax": str(character.hp),
        "HDTotal": character.hit_die,
    }
    for ability, score in character.stats.items():
        values[ability[:3].upper()] = str(score)
        values[MODIFIER_FIELDS[ability]] = f"{character.find_modifier_stat(ability):+d}"
        values[f"ST {ability}"] = f"{character.saving_throws[ability]:+d}"
    for skill, modifier in character.all_skills.items():
        values[SKILL_FIELDS[skill]] = f"{modifier:+d}"
    values |= {field: sheet.get(name, "") for name, field in TEXT_FIELDS.items()}

    checked = [
        *(SAVE_CHECKBOXES[ability] for ability in character.save_proficiencies),
        *(SKILL_CHECKBOXES[skill] for skill in character.skill_proficiencies),
        *(field for name, field in CHECKBOXES.items() if name in sheet),
    ]
    values |= dict.fromkeys(checked, "/Yes")
    return {field: value for field, value in values.items() if value}


def has_sheet_pdf() -> bool:
    """Return whether the official sheet was downloaded."""
    return SHEET_PDF.is_file()


def fill_sheet_pdf(character: Character) -> bytes:
    """Return the first page of the official sheet, filled in. The others have nothing to fill."""
    writer = PdfWriter(clone_from=SHEET_PDF)
    while len(writer.pages) > 1:
        writer.remove_page(1)
    page = writer.pages[0]
    for annotation in page.annotations or []:
        # The attack fields have a fixed font size, which cuts off long names. Size 0 shrinks the text to fit.
        field = annotation.get_object()
        if str(field.get("/T")).startswith("Wpn"):
            field[NameObject("/DA")] = TextStringObject("/Helv 0 Tf 0 g")
    writer.update_page_form_field_values(page, get_field_values(character), auto_regenerate=False)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()
