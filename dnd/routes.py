"""The pages: read the request, then render a template."""

from flask import Blueprint, Response, abort, jsonify, redirect, render_template, request, url_for
lazy from werkzeug.wrappers import Response as BaseResponse

from dnd.character import MAX_BASE_ABILITY, MAX_LEVEL, MIN_BASE_ABILITY, Character, parse_name
from dnd.dice import DIE_SIZES, MAX_DICE, roll_dice
from dnd.rules import CLASSES, RACES, SKILL_ABILITIES, Ability, Skill
from dnd.sheet import COINS, MAX_NUMBER, parse_sheet
from dnd.sheet_pdf import fill_sheet_pdf, has_sheet_pdf
from dnd.storage import delete_character, list_characters, load_character, save_character, update_level, update_sheet

pages = Blueprint("pages", __name__)


@pages.get("/")
def home() -> BaseResponse:
    """Redirect to the dice roller."""
    return redirect(url_for("pages.roll"))


@pages.get("/roll")
def roll() -> str:
    """Show the dice roller, and a roll once the form is submitted."""
    num_sides = _get_whole_number("num_sides", default=6)
    num_dice = _get_whole_number("num_dice", default=1)
    modifier = _get_whole_number("modifier", default=0)
    if num_sides not in DIE_SIZES:
        abort(400, f"num_sides must be one of {', '.join(map(str, DIE_SIZES))}.")
    if not 1 <= num_dice <= MAX_DICE:
        abort(400, f"num_dice must be between 1 and {MAX_DICE}.")
    return render_template(
        "roll.html",
        die_sizes=DIE_SIZES,
        max_dice=MAX_DICE,
        num_sides=num_sides,
        num_dice=num_dice,
        modifier=modifier,
        rolls=roll_dice(num_dice, num_sides) if _is_submitted() else None,
    )


@pages.get("/races")
def races() -> str:
    """Show the list of races, and the chosen one once the form is submitted."""
    race = RACES.get(request.args.get("race") or "Human")
    if race is None:
        abort(404, "There is no race with that name.")
    return render_template("races.html", races=RACES, race=race if _is_submitted() else None)


@pages.get("/classes")
def classes() -> str:
    """Show the list of classes, and the chosen one once the form is submitted."""
    character_class = CLASSES.get(request.args.get("character_class") or "Barbarian")
    if character_class is None:
        abort(404, "There is no class with that name.")
    return render_template(
        "classes.html",
        classes=CLASSES,
        character_class=character_class if _is_submitted() else None,
    )


@pages.get("/characters")
def characters() -> str:
    """Show every saved character."""
    return render_template("character_table.html", characters=list_characters())


@pages.get("/characters/new")
def new_character() -> str:
    """Show the form to create a character."""
    return render_template(
        "create.html",
        races=RACES,
        classes=CLASSES,
        abilities=Ability,
        skills=Skill,
        min_ability=MIN_BASE_ABILITY,
        max_ability=MAX_BASE_ABILITY,
    )


@pages.post("/characters")
def create_character() -> BaseResponse:
    """Save a new character, then redirect to its sheet."""
    form = request.form
    is_manual = form.get("create_type") != "roll"
    base_abilities = None
    if is_manual:
        base_abilities = {ability: _parse_whole_number(ability, form.get(ability, "")) for ability in Ability}
    try:
        character = Character.create(
            form.get("name", ""),
            form.get("race", ""),
            form.get("character_class", ""),
            base_abilities,
            skills=[Skill(skill) for skill in form.getlist("skills")] if is_manual else None,
        )
    except ValueError as error:
        abort(400, str(error))
    char_id = save_character(character).char_id
    return redirect(url_for("pages.show_character", char_id=char_id), code=303)


@pages.get("/characters/<int:char_id>")
def show_character(char_id: int) -> str:
    """Show a character's sheet."""
    return render_template(
        "character_sheet.html",
        character=_find_character(char_id),
        skill_abilities=SKILL_ABILITIES,
        coins=COINS,
        max_number=MAX_NUMBER,
        max_level=MAX_LEVEL,
        can_print=has_sheet_pdf(),
    )


@pages.post("/characters/<int:char_id>")
def update_character(char_id: int) -> BaseResponse:
    """Save the sheet, then show it again, or the PDF if the print button was used."""
    _find_character(char_id)
    try:
        update_sheet(char_id, parse_name(request.form.get("name", "")), parse_sheet(request.form))
    except ValueError as error:
        abort(400, str(error))
    endpoint = "pages.print_character" if "print" in request.form else "pages.show_character"
    return redirect(url_for(endpoint, char_id=char_id), code=303)


@pages.get("/characters/<int:char_id>/print")
def print_character(char_id: int) -> Response:
    """Show the official sheet as a PDF, filled in."""
    character = _find_character(char_id)
    if not has_sheet_pdf():
        abort(404, "The official sheet isn't downloaded. Run: make sheet-pdf")
    return Response(fill_sheet_pdf(character), mimetype="application/pdf")


@pages.post("/characters/<int:char_id>/level-up")
def level_up_character(char_id: int) -> BaseResponse:
    """Add a level, then show the sheet again."""
    character = _find_character(char_id)
    # The form sends the level it showed, so a double click adds one level
    if request.form.get("level") == str(character.level):
        try:
            update_level(character.level_up())
        except ValueError as error:
            abort(400, str(error))
    return redirect(url_for("pages.show_character", char_id=char_id), code=303)


@pages.post("/characters/<int:char_id>/delete")
def remove_character(char_id: int) -> BaseResponse:
    """Delete a character, then show the ones that are left."""
    _find_character(char_id)
    delete_character(char_id)
    return redirect(url_for("pages.characters"), code=303)


@pages.post("/characters/<int:char_id>/roll")
def roll_check(char_id: int) -> Response:
    """Roll a check for a character."""
    character = _find_character(char_id)
    try:
        result = character.roll_check(request.form.get("check_type", ""), request.form.get("check", ""))
    except ValueError as error:
        abort(400, str(error))
    return jsonify(roll=result.roll, modifier=result.modifier, total=result.total)


def _find_character(char_id: int) -> Character:
    character = load_character(char_id)
    if character is None:
        abort(404, "There is no character with that ID.")
    return character


def _is_submitted() -> bool:
    return "submit" in request.args


def _get_whole_number(name: str, default: int) -> int:
    """Read a number from the URL. A missing or empty value gives the default."""
    value = request.args.get(name)
    return _parse_whole_number(name, value) if value else default


def _parse_whole_number(name: str, value: str) -> int:
    try:
        return int(value)
    except ValueError:
        abort(400, f"{name} must be a whole number.")
