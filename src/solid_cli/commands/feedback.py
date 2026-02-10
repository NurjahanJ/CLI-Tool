"""
FeedbackCommand — browse and read feedback artifacts.

Usage:
    solid-cli feedback                      # list all categories
    solid-cli feedback image                # list feedback for images
    solid-cli feedback image --read 1       # read feedback doc #1

Depends on FeedbackWriter abstraction for listing/reading.
"""

from __future__ import annotations

import os
from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort
from solid_cli.core.review_service import FeedbackWriter


class FeedbackCommand(Command):
    """Browse and read feedback artifacts from Gemini reviews."""

    def __init__(self, feedback_writer: FeedbackWriter) -> None:
        self._writer = feedback_writer

    @property
    def name(self) -> str:
        return "feedback"

    @property
    def description(self) -> str:
        return "Browse feedback artifacts (feedback [category] [--read N])"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        remaining = list(args)
        read_idx = None

        if "--read" in remaining:
            idx = remaining.index("--read")
            if idx + 1 < len(remaining):
                try:
                    read_idx = int(remaining[idx + 1])
                except ValueError:
                    output.display_error("--read must be an integer")
                    return 1
                remaining.pop(idx)
                remaining.pop(idx)

        category = " ".join(remaining) if remaining else None

        # If no category, show all categories
        if not category and read_idx is None:
            categories = self._writer.list_categories()
            if not categories:
                output.display("No feedback yet. Run 'review' to generate feedback.")
                return 0
            output.display("\nFeedback categories:\n")
            for cat in categories:
                docs = self._writer.list_existing(cat)
                output.display(f"  {cat}/ ({len(docs)} documents)")
            output.display("")
            return 0

        # List or read docs for a category
        docs = self._writer.list_existing(category)
        if not docs:
            output.display(f"No feedback found for: {category or 'all'}")
            return 0

        if read_idx is not None:
            if read_idx < 1 or read_idx > len(docs):
                output.display_error(
                    f"Document #{read_idx} not found. Range: 1-{len(docs)}"
                )
                return 1
            path = docs[read_idx - 1]
            try:
                content = self._writer.read_document(path)
            except Exception as exc:
                output.display_error(f"Could not read: {exc}")
                return 1
            basename = os.path.basename(path)
            output.display(f"\n{'─'*60}")
            output.display(f"  {basename}")
            output.display(f"{'─'*60}\n")
            output.display(content)
            output.display("")
            return 0

        # List documents
        header = f"Feedback for '{category}'" if category else "All feedback"
        output.display(f"\n{header}:\n")
        for i, path in enumerate(docs, 1):
            basename = os.path.basename(path)
            parent = os.path.basename(os.path.dirname(path))
            output.display(f"  {i}. {parent}/{basename}")
        output.display(f"\nTotal: {len(docs)} document(s)")
        output.display("Use --read N to view a specific document.\n")
        return 0
