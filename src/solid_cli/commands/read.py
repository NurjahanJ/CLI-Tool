"""
ReadCommand — display a research document in the terminal.

Usage:
    solid-cli read "topic"                  # reads the INDEX
    solid-cli read "topic" --doc 2          # reads document #2
    solid-cli read "topic" --summary        # reads the summary

Depends on DocumentWriter abstraction for reading.
"""

from __future__ import annotations

import os
from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort
from solid_cli.core.search_service import DocumentWriter


class ReadCommand(Command):
    """Display a research document in the terminal."""

    def __init__(self, document_writer: DocumentWriter) -> None:
        self._writer = document_writer

    @property
    def name(self) -> str:
        return "read"

    @property
    def description(self) -> str:
        return "Read a research document (--doc N or --summary)"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        if not args:
            output.display_error(
                'Usage: solid-cli read "<topic>" [--doc N] [--summary]'
            )
            return 1

        remaining = list(args)
        doc_num = None
        want_summary = False

        if "--summary" in remaining:
            remaining.remove("--summary")
            want_summary = True

        if "--doc" in remaining:
            idx = remaining.index("--doc")
            if idx + 1 < len(remaining):
                try:
                    doc_num = int(remaining[idx + 1])
                except ValueError:
                    output.display_error("--doc must be an integer")
                    return 1
                remaining.pop(idx)
                remaining.pop(idx)

        topic = " ".join(remaining)
        if not topic:
            output.display_error("Please provide a topic name.")
            return 1

        docs = self._writer.list_existing(topic)
        if not docs:
            output.display_error(f"No documents found for: {topic}")
            return 1

        # Determine which file to read
        target = None
        if want_summary:
            summaries = [d for d in docs if "SUMMARY" in os.path.basename(d).upper()]
            if not summaries:
                output.display_error(
                    f"No summary found for '{topic}'. Run 'summarize' first."
                )
                return 1
            target = summaries[0]
        elif doc_num is not None:
            # Find document by number pattern _NN_
            pattern = f"_{doc_num:02d}_"
            matches = [d for d in docs if pattern in os.path.basename(d)]
            if not matches:
                output.display_error(
                    f"Document #{doc_num} not found for '{topic}'."
                )
                return 1
            target = matches[0]
        else:
            # Default: read the INDEX
            indices = [d for d in docs if "INDEX" in os.path.basename(d).upper()]
            if indices:
                target = indices[0]
            else:
                target = docs[0]

        try:
            content = self._writer.read_document(target)
        except Exception as exc:
            output.display_error(f"Could not read document: {exc}")
            return 1

        basename = os.path.basename(target)
        output.display(f"\n{'─'*60}")
        output.display(f"  {basename}")
        output.display(f"{'─'*60}\n")
        output.display(content)
        output.display("")
        return 0
