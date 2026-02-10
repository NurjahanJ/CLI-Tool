"""
SearchCommand — perform a single web search query.

Usage:
    solid-cli search "What is the latest on quantum computing?"
    solid-cli search --depth agentic "complex multi-faceted question"

Depends on the WebSearchService abstraction via constructor injection.
(Dependency Inversion Principle)
"""

from __future__ import annotations

from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort
from solid_cli.core.search_service import SearchDepth, WebSearchService

_DEPTH_MAP = {"fast": SearchDepth.FAST, "agentic": SearchDepth.AGENTIC, "deep": SearchDepth.DEEP}


class SearchCommand(Command):
    """Run a single web search and display the results."""

    def __init__(self, search_service: WebSearchService) -> None:
        self._search = search_service

    @property
    def name(self) -> str:
        return "search"

    @property
    def description(self) -> str:
        return "Search the web (--depth fast|agentic|deep)"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        if not args:
            output.display_error(
                'Usage: solid-cli search [--depth fast|agentic|deep] "<query>"'
            )
            return 1

        remaining = list(args)
        depth = SearchDepth.FAST

        if "--depth" in remaining:
            idx = remaining.index("--depth")
            if idx + 1 < len(remaining):
                depth_str = remaining[idx + 1].lower()
                if depth_str not in _DEPTH_MAP:
                    output.display_error(
                        f"Invalid depth '{depth_str}'. Choose: fast, agentic, deep"
                    )
                    return 1
                depth = _DEPTH_MAP[depth_str]
                remaining.pop(idx)
                remaining.pop(idx)

        query = " ".join(remaining)
        if not query:
            output.display_error("Please provide a search query.")
            return 1

        output.display(f"\nSearching ({depth.value}): {query}\n")

        try:
            result = self._search.search(query, depth=depth)
        except Exception as exc:
            output.display_error(f"Search failed: {exc}")
            return 1

        output.display(result.content)

        if result.citations:
            output.display(f"\n--- Sources ({len(result.citations)}) ---")
            for i, c in enumerate(result.citations, 1):
                title = c.title or c.url
                output.display(f"  {i}. {title}")
                output.display(f"     {c.url}")

        output.display("")
        return 0
