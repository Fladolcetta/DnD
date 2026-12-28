"""A module to load html pages."""

from __future__ import annotations

from flask import abort, render_template

from dnd.character import Character
from dnd.rules import CLASSES, RACES, Ability
from dnd.sheet_generator import SheetGenerator
from dnd.storage import load_character, save_character
from dnd.text_printer import TextPrinter


class PageLoader:
    """A class to load html pages."""

    def __init__(self) -> None:
        """Initialize the page loader."""

    def load_left_only_page(
        self,
        left_content: str = "",
        subtitle: str = "",
        styles: list | None = None,
        scripts: list | None = None,
    ) -> str:
        """Load the page."""
        if styles is None:
            styles = []
        if scripts is None:
            scripts = []
        other_styles = self.build_styles_string(["container", "inputs", *styles])
        other_scripts = self.build_script_string(scripts)
        content = render_template("left_only_body.html", left_content=left_content)
        return render_template(
            "base.html",
            subtitle=subtitle,
            content=content,
            other_styles=other_styles,
            other_scripts=other_scripts,
        )

    def display_char(self, char: Character) -> str:
        """Display the character sheet."""
        text_printer = TextPrinter()
        key_pairs = SheetGenerator(char).generate_key_pairs()
        details = text_printer.print_character(char)
        basic_info = text_printer.print_basic_stats(char)
        char_id = char.char_id
        content = render_template(
            "character_sheet.html",
            subtitle="Character Sheet",
            char_id=char_id,
            key_pairs=key_pairs,
            details=details,
            basic_info=basic_info,
        )
        other_styles = self.build_styles_string(["sheet"])
        other_scripts = self.build_script_string(["sheet", "roll_check"])
        return render_template(
            "base.html",
            subtitle="Character Sheet",
            content=content,
            other_styles=other_styles,
            other_scripts=other_scripts,
        )

    def load_create_character(self, args: dict) -> str:
        """Load the sheet page."""
        race_list = list(RACES)
        class_list = list(CLASSES)
        left_content = render_template(
            "create.html",
            subtitle="Character Generator",
            race_list=race_list,
            class_list=class_list,
        )
        try:
            if "submit" in args.get("submit"):
                name = str(args.get("name"))
                race = str(args.get("race"))
                create_type = str(args.get("create_type"))
                character_class = str(args.get("character_class"))
                stats = None if create_type == "roll" else {ability: int(args.get(ability)) for ability in Ability}
                return self.display_char(save_character(Character.create(name, race, character_class, stats)))
        except TypeError:
            pass
        return self.load_left_only_page(
            left_content,
            "Character Generator",
            scripts=["create"],
        )

    def load_old_character(self, char_id: int) -> Character:
        """Load the sheet page."""
        char = load_character(char_id)
        if char is None:
            abort(404)
        return char

    def load_old_character_sheet(self, args: dict) -> str:
        """Load the sheet page."""
        char_id = int(args.get("char_id") or 1)
        char = self.load_old_character(char_id)
        return self.display_char(char)

    def build_script_string(self, script_list: list) -> str:
        """Build a string of script tags."""
        script_string = "\n".join(
            f"        <script type='text/javascript' src='/static/{script}.js'></script>" for script in script_list
        )
        return script_string + "\n" if script_list else ""

    def build_styles_string(self, styles_list: list) -> str:
        """Build a string of style tags."""
        styles_string = "\n".join(
            f"    <link rel='stylesheet' type='text/css' href='/static/{style}.css'>" for style in styles_list
        )
        return styles_string + "\n" if styles_list else ""
