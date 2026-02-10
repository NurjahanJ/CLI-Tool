"""
ConsoleOutput — the production implementation of OutputPort.

This is an *adapter* that lives at the outer ring of the architecture.
It depends inward on the OutputPort abstraction; the core never
imports this module.
"""

import sys

from solid_cli.core.interfaces import OutputPort


class ConsoleOutput(OutputPort):
    """Writes messages to stdout / stderr."""

    def display(self, message: str) -> None:
        sys.stdout.write(message + "\n")

    def display_error(self, message: str) -> None:
        sys.stderr.write(f"Error: {message}\n")
