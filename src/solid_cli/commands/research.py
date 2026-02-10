"""
ResearchCommand — autonomous multi-query research on a topic.

Usage:
    solid-cli research "Artificial Intelligence in Healthcare"
    solid-cli research "Rust programming language" --queries 5
    solid-cli research "Topic" --depth agentic --follow-up 2

This command:
  1. Uses the LLM to generate targeted sub-queries for the topic.
  2. Delegates to the ResearchEngine to search, compile, and save.
  3. Optionally performs iterative deepening via gap analysis.
  4. Produces a knowledge-base folder with organized markdown documents.

Dependencies are injected through the constructor.
(Dependency Inversion Principle)
"""

from __future__ import annotations

from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort
from solid_cli.core.research_engine import ResearchEngine
from solid_cli.core.search_service import (
    DocumentWriter,
    LLMService,
    SearchDepth,
    WebSearchService,
)

_DEPTH_MAP = {"fast": SearchDepth.FAST, "agentic": SearchDepth.AGENTIC, "deep": SearchDepth.DEEP}


class ResearchCommand(Command):
    """Autonomously research a topic and build a knowledge base."""

    def __init__(
        self,
        search_service: WebSearchService,
        document_writer: DocumentWriter,
        llm: LLMService,
    ) -> None:
        self._search = search_service
        self._writer = document_writer
        self._llm = llm

    @property
    def name(self) -> str:
        return "research"

    @property
    def description(self) -> str:
        return "Research a topic (--queries N --depth fast|agentic|deep --follow-up N)"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        if not args:
            output.display_error(
                'Usage: solid-cli research "<topic>" '
                "[--queries N] [--depth fast|agentic|deep] [--follow-up N]"
            )
            return 1

        remaining = list(args)
        num_queries = 4
        depth = SearchDepth.FAST
        follow_up = 0

        # Parse flags
        for flag, attr in [("--queries", "num_queries"), ("--follow-up", "follow_up")]:
            if flag in remaining:
                idx = remaining.index(flag)
                if idx + 1 < len(remaining):
                    try:
                        val = int(remaining[idx + 1])
                    except ValueError:
                        output.display_error(f"{flag} must be an integer")
                        return 1
                    if attr == "num_queries":
                        num_queries = val
                    else:
                        follow_up = val
                    remaining.pop(idx)
                    remaining.pop(idx)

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

        topic = " ".join(remaining)
        if not topic:
            output.display_error("Please provide a research topic.")
            return 1

        output.display(f"\nGenerating {num_queries} research queries for: {topic}\n")

        try:
            queries = self._generate_queries(topic, num_queries)
        except Exception as exc:
            output.display_error(f"Failed to generate queries: {exc}")
            return 1

        for i, q in enumerate(queries, 1):
            output.display(f"  Q{i}: {q}")
        output.display("")

        engine = ResearchEngine(
            self._search, self._writer, output, llm=self._llm,
        )
        return engine.run(topic, queries, depth=depth, follow_up_rounds=follow_up)

    def _generate_queries(self, topic: str, count: int) -> list[str]:
        """Use the LLM to break a topic into targeted search queries."""
        system_prompt = (
            "You are a research assistant. Given a topic, generate "
            f"exactly {count} specific, diverse web search queries "
            "that would thoroughly cover the topic. Return ONLY the "
            "queries, one per line, with no numbering or bullets."
        )
        raw = self._llm.generate(system_prompt, topic)
        queries = [
            line.strip()
            for line in raw.strip().splitlines()
            if line.strip()
        ]
        return queries[:count]
