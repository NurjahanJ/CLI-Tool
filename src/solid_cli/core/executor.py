"""
CommandExecutor — orchestrates command look-up and execution.

Single Responsibility: this class only resolves a command name and
delegates to the Command.  It does *not* know how to parse CLI
arguments, register commands, or format output.

Dependency Inversion: it depends on the CommandRegistry and OutputPort
abstractions, never on concrete implementations.
"""

from __future__ import annotations

from typing import Sequence

from solid_cli.core.interfaces import OutputPort
from solid_cli.core.registry import CommandRegistry


class CommandExecutor:
    """Resolves and runs a named command."""

    def __init__(self, registry: CommandRegistry, output: OutputPort) -> None:
        self._registry = registry
        self._output = output

    def execute(self, command_name: str, args: Sequence[str]) -> int:
        """Look up *command_name* and execute it.

        Returns the command's exit code, or 1 if the command is unknown.
        """
        command = self._registry.get(command_name)
        if command is None:
            self._output.display_error(
                f"Unknown command: '{command_name}'. "
                "Type 'help' to see available commands."
            )
            return 1
        return command.execute(args, self._output)
