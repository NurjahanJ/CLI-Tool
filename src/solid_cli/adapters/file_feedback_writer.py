"""
FileFeedbackWriter — persists FeedbackDocuments as markdown files.

Documents are organized into a feedback directory structure:

    feedback/
    └── <category-slug>/
        ├── review_001_image.md
        ├── review_002_video.md
        └── ...

Single Responsibility: this class only writes/reads feedback files.
"""

from __future__ import annotations

import os
import re
from typing import List, Optional

from solid_cli.core.review_service import FeedbackDocument, FeedbackWriter


def _slug(text: str) -> str:
    """Derive a directory/file name from a string."""
    s = text.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    return re.sub(r"-+", "-", s).strip("-")[:80]


class FileFeedbackWriter(FeedbackWriter):
    """Writes feedback documents as .md files under a base directory."""

    def __init__(self, base_dir: str) -> None:
        self._base_dir = base_dir

    def write(self, document: FeedbackDocument) -> str:
        cat_dir = os.path.join(self._base_dir, _slug(document.category))
        os.makedirs(cat_dir, exist_ok=True)
        path = os.path.join(cat_dir, document.filename)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(document.content)
        return path

    def list_existing(self, category: Optional[str] = None) -> List[str]:
        if category:
            search_dir = os.path.join(self._base_dir, _slug(category))
        else:
            search_dir = self._base_dir

        if not os.path.isdir(search_dir):
            return []

        paths: List[str] = []
        for root, _dirs, files in os.walk(search_dir):
            for f in sorted(files):
                if f.endswith(".md"):
                    paths.append(os.path.join(root, f))
        return paths

    def read_document(self, path: str) -> str:
        if not os.path.isabs(path):
            path = os.path.join(self._base_dir, path)
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()

    def list_categories(self) -> List[str]:
        if not os.path.isdir(self._base_dir):
            return []
        return sorted(
            d for d in os.listdir(self._base_dir)
            if os.path.isdir(os.path.join(self._base_dir, d))
        )
