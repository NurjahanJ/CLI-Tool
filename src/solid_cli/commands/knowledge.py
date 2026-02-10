"""
KnowledgeCommand — browse the local knowledge base.

Usage:
    solid-cli knowledge              # list all topics
    solid-cli knowledge "AI"         # list documents for a topic

Depends on DocumentWriter abstraction for listing.
"""

from __future__ import annotations

import os
from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort
from solid_cli.core.search_service import DocumentWriter


class KnowledgeCommand(Command):
    """Browse the local research knowledge base."""

    def __init__(self, document_writer: DocumentWriter) -> None:
        self._writer = document_writer

    @property
    def name(self) -> str:
        return "knowledge"

    @property
    def description(self) -> str:
        return "List saved research documents in the knowledge base"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        topic = " ".join(args) if args else None

        docs = self._writer.list_existing(topic)

        if not docs:
            if topic:
                output.display(f"No documents found for topic: {topic}")
            else:
                output.display("Knowledge base is empty. Run 'research' to get started.")
            return 0

        header = f"Documents for '{topic}'" if topic else "All research documents"
        output.display(f"\n{header}:\n")
        for path in docs:
            # Show relative path from the research directory
            basename = os.path.basename(path)
            parent = os.path.basename(os.path.dirname(path))
            output.display(f"  {parent}/{basename}")

        output.display(f"\nTotal: {len(docs)} document(s)\n")
        return 0
