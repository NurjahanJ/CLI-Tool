"""GreetCommand — a simple example command."""

from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort


class GreetCommand(Command):
    """Says hello to the user."""

    @property
    def name(self) -> str:
        return "greet"

    @property
    def description(self) -> str:
        return "Greet someone by name (default: World)"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        target = args[0] if args else "World"
        output.display(f"Hello, {target}!")
        return 0
