"""VersionCommand — displays the package version."""

from typing import Sequence

import solid_cli
from solid_cli.core.interfaces import Command, OutputPort


class VersionCommand(Command):
    """Prints the current version of the CLI."""

    @property
    def name(self) -> str:
        return "version"

    @property
    def description(self) -> str:
        return "Display the CLI version"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        output.display(f"solid-cli v{solid_cli.__version__}")
        return 0
