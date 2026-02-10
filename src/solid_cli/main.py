"""
Composition Root & Entry Point
===============================

This is the *only* place where concrete classes are instantiated and
wired together.  Uncle Bob calls this the **Main Component** — it sits
at the outermost ring of the architecture and is the dirtiest module
in the system because it knows about every concrete class.

To add a new command:
  1. Import its class.
  2. Instantiate it.
  3. Register it with the registry.

No other file needs to change.  (Open/Closed Principle)
"""

import os
import sys
from pathlib import Path
from typing import Sequence

from dotenv import load_dotenv

from solid_cli.adapters.console_output import ConsoleOutput
from solid_cli.adapters.file_document_writer import FileDocumentWriter
from solid_cli.adapters.file_feedback_writer import FileFeedbackWriter
from solid_cli.adapters.openai_llm import OpenAILLMService
from solid_cli.adapters.openai_search import OpenAIWebSearchService
from solid_cli.core.executor import CommandExecutor
from solid_cli.core.registry import CommandRegistry

from solid_cli.commands.agent_help import AgentHelpCommand
from solid_cli.commands.download import DownloadCommand
from solid_cli.commands.feedback import FeedbackCommand
from solid_cli.commands.greet import GreetCommand
from solid_cli.commands.help import HelpCommand
from solid_cli.commands.knowledge import KnowledgeCommand
from solid_cli.commands.read import ReadCommand
from solid_cli.commands.research import ResearchCommand
from solid_cli.commands.review import ReviewCommand
from solid_cli.commands.search import SearchCommand
from solid_cli.commands.summarize import SummarizeCommand
from solid_cli.commands.version import VersionCommand


def _find_dotenv() -> str:
    """Walk up from CWD to find a .env file."""
    current = Path.cwd()
    while True:
        candidate = current / ".env"
        if candidate.is_file():
            return str(candidate)
        parent = current.parent
        if parent == current:
            break
        current = parent
    return ".env"


def compose() -> CommandExecutor:
    """Wire the object graph — pure dependency injection, no framework."""
    load_dotenv(_find_dotenv())

    output = ConsoleOutput()
    registry = CommandRegistry()

    openai_key = os.environ.get("OPENAI_API_KEY", "")
    gemini_key = os.environ.get("GEMINI_API_KEY", "")

    # Infrastructure adapters — research
    research_dir = os.path.join(os.getcwd(), "research")
    search_service = OpenAIWebSearchService(api_key=openai_key) if openai_key else None
    llm_service = OpenAILLMService(api_key=openai_key) if openai_key else None
    document_writer = FileDocumentWriter(base_dir=research_dir)

    # Infrastructure adapters — review / feedback
    feedback_dir = os.path.join(os.getcwd(), "feedback")
    samples_dir = os.path.join(os.getcwd(), "samples")
    feedback_writer = FileFeedbackWriter(base_dir=feedback_dir)

    # Gemini review service (lazy import to avoid errors if not installed)
    review_service = None
    if gemini_key:
        from solid_cli.adapters.gemini_review import GeminiReviewService
        review_service = GeminiReviewService(api_key=gemini_key)

    # --- Register commands here -----------------------------------
    registry.register(GreetCommand())
    registry.register(VersionCommand())

    if search_service and llm_service:
        registry.register(SearchCommand(search_service))
        registry.register(
            ResearchCommand(
                search_service=search_service,
                document_writer=document_writer,
                llm=llm_service,
            )
        )
        registry.register(SummarizeCommand(document_writer, llm_service))

    registry.register(KnowledgeCommand(document_writer))
    registry.register(ReadCommand(document_writer))

    if review_service:
        registry.register(ReviewCommand(review_service, feedback_writer))

    registry.register(FeedbackCommand(feedback_writer))
    registry.register(DownloadCommand(samples_dir))
    registry.register(AgentHelpCommand())
    registry.register(HelpCommand(registry))
    # --------------------------------------------------------------

    return CommandExecutor(registry, output)


def main(argv: Sequence[str] | None = None) -> int:
    """Parse minimal CLI args and delegate to the executor."""
    args = list(argv if argv is not None else sys.argv[1:])

    if not args:
        args = ["help"]

    command_name = args[0]
    command_args = args[1:]

    executor = compose()
    return executor.execute(command_name, command_args)


if __name__ == "__main__":
    raise SystemExit(main())
