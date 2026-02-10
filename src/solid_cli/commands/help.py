"""HelpCommand — lists every registered command.

This command receives the *registry* through constructor injection
(Dependency Inversion), so it can enumerate commands without coupling
to any concrete command class.
"""

from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort
from solid_cli.core.registry import CommandRegistry


class HelpCommand(Command):
    """Lists all available commands."""

    def __init__(self, registry: CommandRegistry) -> None:
        self._registry = registry

    @property
    def name(self) -> str:
        return "help"

    @property
    def description(self) -> str:
        return "Show this help message"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        output.display("Available commands:\n")
        for cmd in self._registry.all_commands():
            output.display(f"  {cmd.name:<16} {cmd.description}")
        output.display("")
        return 0
