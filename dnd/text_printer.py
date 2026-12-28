"""A module for printing text to the console."""

from __future__ import annotations

from dnd.character import Character, ability_modifier


class TextPrinter:
    """A class to print text to the console."""

    def __init__(self) -> None:
        """Initialize the TextPrinter."""
        self.text_to_print = ""

    def update_text_to_print(self, text: str) -> None:
        """Print the text."""
        self.text_to_print += text + "\n"

    def split_string(self, string: str) -> str:
        """Split the string."""
        string_array = string.split("\n")
        join_string = "</p><p>"
        return "<p>" + join_string.join(string_array) + "</p>"

    def bolded(self, text: str) -> None:
        """Print the text in bold."""
        self.update_text_to_print(f"<b>{text}</b>")

    def list_to_dict(self, list_object: list) -> dict:
        """Convert a list to a dictionary."""
        return dict(enumerate(list_object))

    def sort_dict(self, dict_object: dict) -> dict:
        """Sort the dictionary."""
        return dict(sorted(dict_object.items()))

    def print_data(self, data: list | dict, title: str) -> None:
        """Print the dictionary."""
        if data:
            if isinstance(data, list):
                data = self.list_to_dict(data)
            sorted_data = self.sort_dict(data)
            self.bolded(f"{title}:")
            for value in sorted_data.values():
                self.update_text_to_print(f" - {value}")

    def print_single_value(self, value: int | str, title: str) -> None:
        """Print a single value."""
        self.update_text_to_print(f"<b>{title}</b>: {value}")

    def print_dict_with_modifiers(self, data: dict, title: str) -> None:
        """Print the dictionary with modifiers."""
        if data:
            sorted_data = self.sort_dict(data)
            self.bolded(f"{title}:")
            for key, value in sorted_data.items():
                self.update_text_to_print(f" - {key}: {self.print_modifiers(value)}")

    def print_dict_with_data_and_modifiers(self, data: dict, title: str) -> None:
        """Print the dictionary with data and modifiers."""
        if data:
            sorted_data = self.sort_dict(data)

            self.bolded(f"{title}:")
            for key, value in sorted_data.items():
                self.update_text_to_print(
                    f" - {key}: {value} ({self.print_modifiers(ability_modifier(value))})",
                )

    def print_modifiers(self, value: int) -> str:
        """Print the modifiers of the value."""
        return f"+{value}" if value >= 0 else f"{value}"

    def print_character(self, character: Character) -> str:
        """Print the character."""
        self.text_to_print = ""
        self.print_single_value(character.name, "Name")
        self.print_single_value(character.race, "Race")
        self.print_single_value(character.dnd_class, "Class")
        self.print_single_value(character.level, "Level")
        self.print_single_value(character.hp, "HP")
        self.print_single_value(character.ac, "AC")
        self.print_single_value(character.initiative, "Initiative")
        self.print_single_value(character.proficiency_bonus, "Proficiency Bonus")
        self.print_single_value(character.passive_perception, "Passive Perception")
        self.print_single_value(character.hit_die, "Hit Die")
        self.print_single_value(character.speed, "Speed")
        self.print_data(character.languages, "Languages")
        self.print_data(character.traits, "Traits")
        self.print_data(character.skill_proficiencies, "Proficiencies")
        self.print_dict_with_data_and_modifiers(character.stats, "Stats")
        self.print_dict_with_modifiers(character.all_skills, "Skills")
        self.print_dict_with_modifiers(character.saving_throws, "Saving Throws")
        return self.split_string(self.text_to_print)

    def print_basic_stats(self, character: Character) -> str:
        """Print the basic stats."""
        self.text_to_print = ""
        self.print_single_value(character.race, "Race")
        self.print_single_value(character.dnd_class, "Class")
        self.print_dict_with_data_and_modifiers(character.stats, "Stats")
        return self.split_string(self.text_to_print)
