"""
SummarizeCommand — produce a consolidated summary of a research topic.

Usage:
    solid-cli summarize "Python packaging best practices 2026"

Reads all documents for a topic from the knowledge base, feeds them
to the LLM, and saves a polished executive summary document.

Dependencies are injected through the constructor.
(Dependency Inversion Principle)
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort
from solid_cli.core.search_service import DocumentWriter, LLMService, ResearchDocument


class SummarizeCommand(Command):
    """Summarize all research on a topic into one consolidated document."""

    def __init__(
        self,
        document_writer: DocumentWriter,
        llm: LLMService,
    ) -> None:
        self._writer = document_writer
        self._llm = llm

    @property
    def name(self) -> str:
        return "summarize"

    @property
    def description(self) -> str:
        return "Create an executive summary of a researched topic"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        if not args:
            output.display_error(
                'Usage: solid-cli summarize "<topic>"'
            )
            return 1

        topic = " ".join(args)
        docs = self._writer.list_existing(topic)

        if not docs:
            output.display_error(
                f"No research documents found for: {topic}\n"
                "Run 'research' first to gather information."
            )
            return 1

        # Filter out INDEX files — we want raw research only
        content_docs = [d for d in docs if "INDEX" not in d and "SUMMARY" not in d]
        if not content_docs:
            output.display_error("No content documents found (only index/summary).")
            return 1

        output.display(f"\nSummarizing {len(content_docs)} documents on: {topic}\n")

        # Read all documents
        combined = []
        for path in content_docs:
            try:
                text = self._writer.read_document(path)
                combined.append(text)
            except Exception as exc:
                output.display_error(f"  Could not read {path}: {exc}")

        if not combined:
            output.display_error("Failed to read any documents.")
            return 1

        all_text = "\n\n---\n\n".join(combined)

        # Truncate if extremely long to stay within context limits
        max_chars = 60000
        if len(all_text) > max_chars:
            all_text = all_text[:max_chars] + "\n\n[... truncated for length ...]"

        output.display("  Generating executive summary...\n")

        system_prompt = (
            "You are a senior research analyst. You will be given multiple "
            "research documents on a single topic. Produce a comprehensive, "
            "well-structured executive summary in Markdown format that:\n"
            "1. Opens with a brief abstract (2-3 sentences)\n"
            "2. Covers all key findings organized by theme\n"
            "3. Highlights important trends, data points, and expert opinions\n"
            "4. Notes any contradictions or debates in the research\n"
            "5. Ends with a 'Key Takeaways' bullet list\n"
            "6. Preserves source citations where relevant\n\n"
            "Be thorough but concise. Use clear headings and structure."
        )

        try:
            summary_text = self._llm.generate(system_prompt, all_text)
        except Exception as exc:
            output.display_error(f"Summary generation failed: {exc}")
            return 1

        # Build the summary document with frontmatter
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        import re
        slug = re.sub(r"[^\w\s-]", "", topic.lower().strip())
        slug = re.sub(r"[\s_]+", "-", slug)
        slug = re.sub(r"-+", "-", slug).strip("-")[:80]

        content = "\n".join([
            "---",
            f'topic: "{topic}"',
            f"date: {timestamp}",
            "type: executive_summary",
            f"source_documents: {len(content_docs)}",
            "---",
            "",
            f"# Executive Summary: {topic}",
            "",
            f"> Auto-generated: {timestamp} | Based on {len(content_docs)} research documents",
            "",
            "---",
            "",
            summary_text,
        ])

        doc = ResearchDocument(
            topic=topic,
            filename=f"{slug}_SUMMARY.md",
            content=content,
        )
        path = self._writer.write(doc)

        output.display(summary_text)
        output.display(f"\n  Summary saved: {path}\n")
        return 0
