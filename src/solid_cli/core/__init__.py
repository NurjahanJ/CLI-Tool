"""Core abstractions — the stable center of the architecture."""

from solid_cli.core.interfaces import Command, OutputPort
from solid_cli.core.registry import CommandRegistry
from solid_cli.core.executor import CommandExecutor

__all__ = ["Command", "OutputPort", "CommandRegistry", "CommandExecutor"]
