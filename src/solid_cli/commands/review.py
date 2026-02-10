"""
ReviewCommand — send text, images, video, or audio to Gemini for review.

Usage:
    solid-cli review text "Check this essay for clarity" --file essay.txt
    solid-cli review text "Review this code" --input "def foo(): pass"
    solid-cli review image "Describe this image" --file photo.jpg
    solid-cli review video "Summarize this video" --file clip.mp4
    solid-cli review audio "Transcribe this audio" --file recording.mp3

Dependencies are injected through the constructor.
(Dependency Inversion Principle)
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort
from solid_cli.core.review_service import (
    FeedbackDocument,
    FeedbackWriter,
    MediaType,
    ReviewRequest,
    ReviewService,
)

_TYPE_MAP = {
    "text": MediaType.TEXT,
    "image": MediaType.IMAGE,
    "video": MediaType.VIDEO,
    "audio": MediaType.AUDIO,
    "document": MediaType.DOCUMENT,
    "doc": MediaType.DOCUMENT,
}


def _slug(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    return re.sub(r"-+", "-", s).strip("-")[:60]


class ReviewCommand(Command):
    """Send content to Gemini for multimodal review and save feedback."""

    def __init__(
        self,
        review_service: ReviewService,
        feedback_writer: FeedbackWriter,
    ) -> None:
        self._review = review_service
        self._writer = feedback_writer

    @property
    def name(self) -> str:
        return "review"

    @property
    def description(self) -> str:
        return "Review text/image/video/audio via Gemini (review <type> <prompt> --file <path>)"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        if len(args) < 2:
            output.display_error(
                'Usage: solid-cli review <text|image|video|audio|doc> "<prompt>" '
                "[--file <path>] [--input <text>] [--category <name>]"
            )
            return 1

        remaining = list(args)

        # Parse media type
        type_str = remaining.pop(0).lower()
        if type_str not in _TYPE_MAP:
            output.display_error(
                f"Unknown media type '{type_str}'. "
                "Choose: text, image, video, audio, doc"
            )
            return 1
        media_type = _TYPE_MAP[type_str]

        # Parse flags
        file_path = None
        inline_text = None
        category = type_str

        flags_to_parse = {"--file": "file_path", "--input": "inline_text", "--category": "category"}
        for flag, attr in flags_to_parse.items():
            if flag in remaining:
                idx = remaining.index(flag)
                if idx + 1 < len(remaining):
                    val = remaining[idx + 1]
                    if attr == "file_path":
                        file_path = val
                    elif attr == "inline_text":
                        inline_text = val
                    elif attr == "category":
                        category = val
                    remaining.pop(idx)
                    remaining.pop(idx)

        prompt = " ".join(remaining) if remaining else "Provide a detailed quality review of this content."

        if media_type != MediaType.TEXT and not file_path:
            output.display_error(f"--file is required for {type_str} review.")
            return 1

        if file_path and not os.path.isfile(file_path):
            output.display_error(f"File not found: {file_path}")
            return 1

        output.display(f"\nReviewing ({type_str}): {prompt}")
        if file_path:
            output.display(f"  File: {file_path}")
        output.display("")

        request = ReviewRequest(
            media_type=media_type,
            file_path=file_path,
            text_content=inline_text,
            prompt=prompt,
        )

        try:
            result = self._review.review(request)
        except Exception as exc:
            output.display_error(f"Review failed: {exc}")
            return 1

        output.display(result.review_text)

        # Save feedback document
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
        source_slug = _slug(os.path.basename(file_path)) if file_path else "inline"
        filename = f"review_{timestamp}_{type_str}_{source_slug}.md"

        content = "\n".join([
            "---",
            f'category: "{category}"',
            f'media_type: "{type_str}"',
            f'source: "{file_path or "inline"}"',
            f"date: {timestamp}",
            f'prompt: "{prompt}"',
            "---",
            "",
            f"# Review: {os.path.basename(file_path) if file_path else 'Inline Text'}",
            "",
            f"> Type: {type_str} | Date: {timestamp}",
            f"> Prompt: {prompt}",
            "",
            "---",
            "",
            result.review_text,
        ])

        doc = FeedbackDocument(
            category=category,
            filename=filename,
            content=content,
        )
        path = self._writer.write(doc)
        output.display(f"\n  Feedback saved: {path}\n")
        return 0
