"""
Interfaces (abstractions) that define the contracts for the system.

These are the stable, inward-facing boundaries of the architecture.
Nothing in this module depends on anything concrete — everything else
depends on *these* abstractions.  (Dependency Inversion Principle)

Each interface is intentionally small and focused.
(Interface Segregation Principle)
"""

from abc import ABC, abstractmethod
from typing import Sequence


class OutputPort(ABC):
    """Boundary for presenting output to the user.

    By programming against this abstraction the core never knows whether
    output goes to stdout, a GUI, a log file, or a test double.
    """

    @abstractmethod
    def display(self, message: str) -> None:
        """Display a normal message."""

    @abstractmethod
    def display_error(self, message: str) -> None:
        """Display an error message."""


class Command(ABC):
    """The contract every CLI command must satisfy.

    Single Responsibility: a Command knows *only* how to execute one
    piece of business logic.

    Liskov Substitution: any concrete Command is fully substitutable
    wherever a Command is expected.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """The token the user types to invoke this command."""

    @property
    @abstractmethod
    def description(self) -> str:
        """A one-line help string shown in the command listing."""

    @abstractmethod
    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        """Run the command.

        Parameters
        ----------
        args : Sequence[str]
            Positional arguments supplied after the command name.
        output : OutputPort
            The output boundary to write results to.

        Returns
        -------
        int
            Exit code (0 = success).
        """
