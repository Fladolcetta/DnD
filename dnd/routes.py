"""The pages: read the request, then render a template."""

from flask import Blueprint, Response, abort, jsonify, redirect, render_template, request, url_for
from werkzeug.wrappers import Response as BaseResponse

from dnd.dice import DIE_SIZES, MAX_DICE, roll_dice
from dnd.page_loader import PageLoader
from dnd.rules import CLASSES, RACES
from dnd.storage import list_characters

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


@pages.get("/table")
def table() -> str:
    """Show every saved character."""
    return render_template("character_table.html", characters=list_characters())


@pages.get("/character_sheet")
def character_sheet() -> str:
    """Show the create form, or create a character once it is submitted."""
    return PageLoader().load_create_character(request.args.to_dict())


@pages.get("/load_character")
def load_character() -> str:
    """Show a saved character."""
    return PageLoader().load_old_character_sheet(request.args.to_dict())


@pages.post("/roll_check")
def roll_check() -> Response:
    """Roll a check for a saved character."""
    data = request.get_json()
    character = PageLoader().load_old_character(int(data["char_id"]))
    return jsonify(result=str(character.roll_check(data["check_type"], data["check"])))


def _is_submitted() -> bool:
    return "submit" in request.args


def _get_whole_number(name: str, default: int) -> int:
    """Read a number from the URL. A missing or empty value gives the default."""
    value = request.args.get(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        abort(400, f"{name} must be a whole number.")
