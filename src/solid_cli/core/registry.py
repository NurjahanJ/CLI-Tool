"""
CommandRegistry — the single place where commands are catalogued.

Open/Closed Principle: new commands are *added* to the registry;
existing code never needs to change.

Single Responsibility: this class only maps names → Command instances.
"""

from __future__ import annotations

from typing import Dict, Optional, Sequence

from solid_cli.core.interfaces import Command


class CommandRegistry:
    """An in-memory catalogue of available commands."""

    def __init__(self) -> None:
        self._commands: Dict[str, Command] = {}

    def register(self, command: Command) -> None:
        """Register a command.  Raises ValueError on duplicate names."""
        if command.name in self._commands:
            raise ValueError(
                f"Command '{command.name}' is already registered."
            )
        self._commands[command.name] = command

    def get(self, name: str) -> Optional[Command]:
        """Look up a command by name.  Returns None when not found."""
        return self._commands.get(name)

    def all_commands(self) -> Sequence[Command]:
        """Return every registered command in alphabetical order."""
        return sorted(self._commands.values(), key=lambda c: c.name)
