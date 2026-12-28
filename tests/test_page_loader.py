"""Tests for the PageLoader class."""

from unittest.mock import call, patch

from dnd.character import Character
from dnd.page_loader import PageLoader
from dnd.rules import CLASSES, RACES


def test_page_loader_initialization() -> None:
    """Test the initialization of the PageLoader class."""
    page_loader = PageLoader()
    assert page_loader


@patch("dnd.page_loader.render_template")
def test_load_left_right_page(mock_render_template) -> None:
    """Test the load_left_right_page method."""
    mock_render_template.return_value = "<html>Mocked HTML</html>"
    page_loader = PageLoader()

    result = page_loader.load_left_right_page("left", "right", "Subtitle")

    calls = [
        call("left_right_split_body.html", left_content="left", right_content="right"),
        call(
            "base.html",
            subtitle="Subtitle",
            content="<html>Mocked HTML</html>",
            other_styles="    <link rel='stylesheet' type='text/css' href='/static/container.css'>\n    <link rel='stylesheet' type='text/css' href='/static/left_and_right.css'>\n    <link rel='stylesheet' type='text/css' href='/static/inputs.css'>\n",
        ),
    ]
    mock_render_template.assert_has_calls(calls)
    assert result == "<html>Mocked HTML</html>"


@patch("dnd.page_loader.render_template")
def test_load_left_only_page(mock_render_template) -> None:
    """Test the load_left_only_page method."""
    mock_render_template.return_value = "<html>Mocked HTML</html>"
    page_loader = PageLoader()

    result = page_loader.load_left_only_page("left", "Subtitle")

    calls = [
        call("left_only_body.html", left_content="left"),
        call(
            "base.html",
            subtitle="Subtitle",
            content="<html>Mocked HTML</html>",
            other_styles="    <link rel='stylesheet' type='text/css' href='/static/container.css'>\n    <link rel='stylesheet' type='text/css' href='/static/inputs.css'>\n",
            other_scripts="",
        ),
    ]
    mock_render_template.assert_has_calls(calls)
    assert result == "<html>Mocked HTML</html>"


@patch("dnd.page_loader.render_template")
@patch("dnd.page_loader.TextPrinter")
@patch("dnd.page_loader.SheetGenerator")
def test_display_char(mock_sheet_generator, mock_text_printer, mock_render_template) -> None:
    """Test the display_char method."""
    mock_render_template.return_value = "<html>Mocked HTML</html>"
    mock_sheet_generator.return_value.generate_key_pairs.return_value = {}
    mock_text_printer.return_value.print_character.return_value = "Character Details"
    mock_text_printer.return_value.print_basic_stats.return_value = "Basic Stats"

    page_loader = PageLoader()
    result = page_loader.display_char(Character.create("Name", "Human", "Bard"))

    calls = [
        call(
            "character_sheet.html",
            subtitle="Character Sheet",
            char_id=None,
            key_pairs={},
            details="Character Details",
            basic_info="Basic Stats",
        ),
        call(
            "base.html",
            subtitle="Character Sheet",
            content="<html>Mocked HTML</html>",
            other_styles="    <link rel='stylesheet' type='text/css' href='/static/sheet.css'>\n",
            other_scripts="        <script type='text/javascript' src='/static/sheet.js'></script>\n        <script type='text/javascript' src='/static/roll_check.js'></script>\n",
        ),
    ]
    mock_render_template.assert_has_calls(calls)

    assert result == "<html>Mocked HTML</html>"


@patch("dnd.page_loader.render_template")
@patch("dnd.page_loader.TextPrinter")
def test_load_roll(mock_text_printer, mock_render_template) -> None:
    """Test the load_roll method."""
    mock_render_template.return_value = "<html>Mocked HTML</html>"
    mock_text_printer.return_value.print_roll.return_value = "Roll Result"

    page_loader = PageLoader()
    args = {"num_sides": "6", "num_dice": "2", "modifier": "1", "submit": "submit"}

    result = page_loader.load_roll(args)

    mock_render_template.assert_any_call(
        "roll.html",
        num_sides=6,
        num_dice=2,
        modifier=1,
    )
    mock_text_printer.return_value.print_roll.assert_called_once_with(2, 6, 1)
    assert result == "<html>Mocked HTML</html>"


@patch("dnd.page_loader.render_template")
@patch("dnd.page_loader.TextPrinter")
def test_load_races(mock_text_printer, mock_render_template) -> None:
    """Test the load_races method."""
    mock_render_template.return_value = "<html>Mocked HTML</html>"
    mock_text_printer.return_value.print_race_info.return_value = "Race Info"

    page_loader = PageLoader()
    args = {"race": "Elf", "submit": "submit"}

    result = page_loader.load_races(args)

    mock_render_template.assert_any_call("race.html", race_list=list(RACES))
    mock_text_printer.return_value.print_race_info.assert_called_once_with("Elf")
    assert result == "<html>Mocked HTML</html>"


@patch("dnd.page_loader.render_template")
@patch("dnd.page_loader.TextPrinter")
def test_load_classes(mock_text_printer, mock_render_template) -> None:
    """Test the load_classes method."""
    mock_render_template.return_value = "<html>Mocked HTML</html>"
    mock_text_printer.return_value.print_class_info.return_value = "Class Info"

    page_loader = PageLoader()
    args = {"character_class": "Wizard", "submit": "submit"}

    result = page_loader.load_classes(args)

    mock_render_template.assert_any_call(
        "class.html",
        class_list=list(CLASSES),
    )
    mock_text_printer.return_value.print_class_info.assert_called_once_with("Wizard")
    assert result == "<html>Mocked HTML</html>"


@patch("dnd.page_loader.render_template")
def test_left_right_dance(mock_render_template) -> None:
    """Test the left_right_dance method."""
    mock_render_template.return_value = "<html>Mocked HTML</html>"
    page_loader = PageLoader()

    # Test with submit
    result = page_loader.left_right_dance("submit", "left", "right", "Subtitle")
    mock_render_template.assert_any_call(
        "left_right_split_body.html",
        left_content="left",
        right_content="right",
    )
    assert result == "<html>Mocked HTML</html>"

    # Test without submit
    result = page_loader.left_right_dance(None, "left", "right", "Subtitle")
    mock_render_template.assert_any_call(
        "left_right_split_body.html",
        left_content="left",
        right_content="",
    )
    assert result == "<html>Mocked HTML</html>"


def test_build_script_string() -> None:
    """Test the build_script_string method."""
    page_loader = PageLoader()
    result = page_loader.build_script_string(["sheet", "roll"])
    assert (
        result
        == "        <script type='text/javascript' src='/static/sheet.js'></script>\n        <script type='text/javascript' src='/static/roll.js'></script>\n"
    )


def test_build_styles_string() -> None:
    """Test the build_styles_string method."""
    page_loader = PageLoader()
    result = page_loader.build_styles_string(["sheet", "roll"])
    assert (
        result
        == "    <link rel='stylesheet' type='text/css' href='/static/sheet.css'>\n    <link rel='stylesheet' type='text/css' href='/static/roll.css'>\n"
    )
