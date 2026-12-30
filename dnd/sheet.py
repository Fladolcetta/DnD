"""The parts of a character sheet that the player fills in."""

lazy from collections.abc import Mapping

COINS = ("cp", "sp", "ep", "gp", "pp")
DEATH_SAVE_FIELDS = tuple(f"death_{result}_{number}" for result in ("success", "failure") for number in (1, 2, 3))
ATTACK_FIELDS = tuple(f"attack_{column}_{row}" for row in (1, 2, 3) for column in ("name", "bonus", "damage"))

NUMBER_FIELDS = ("experience", "current_hp", "temporary_hp", "hit_dice", *COINS)
CHECKBOX_FIELDS = ("inspiration", *DEATH_SAVE_FIELDS)
TEXT_FIELDS = (
    "background",
    "player_name",
    "alignment",
    *ATTACK_FIELDS,
    "attack_notes",
    "equipment",
    "personality",
    "ideals",
    "bonds",
    "flaws",
    "features",
    "proficiencies",
)

MAX_NUMBER = 1_000_000
MAX_TEXT_LENGTH = 10_000


def parse_sheet(form: Mapping[str, str]) -> dict[str, str]:
    """Return the known fields that are filled in, or raise ValueError for a bad value."""
    sheet = {name: "on" for name in CHECKBOX_FIELDS if name in form}
    for name in NUMBER_FIELDS:
        sheet[name] = _parse_number(name, form.get(name, "").strip())
    for name in TEXT_FIELDS:
        sheet[name] = form.get(name, "").replace("\r\n", "\n")
        if len(sheet[name]) > MAX_TEXT_LENGTH:
            message = f"{name} must be at most {MAX_TEXT_LENGTH} characters."
            raise ValueError(message)
    return sheet


def _parse_number(name: str, value: str) -> str:
    """Return a whole number as text. A blank field stays blank."""
    if not value:
        return ""
    is_valid = value.isascii() and value.isdigit() and len(value) <= len(str(MAX_NUMBER)) and int(value) <= MAX_NUMBER
    if not is_valid:
        message = f"{name} must be a whole number between 0 and {MAX_NUMBER}."
        raise ValueError(message)
    return str(int(value))
