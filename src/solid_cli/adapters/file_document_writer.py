"""
FileDocumentWriter — persists ResearchDocuments as markdown files.

Documents are organized into a knowledge base directory structure:

    research/
    └── <topic-slug>/
        ├── <topic>_INDEX.md
        ├── <topic>_01_<query-slug>.md
        └── <topic>_02_<query-slug>.md

Single Responsibility: this class only writes files.  It does not
decide *what* to write or *when* — that's the ResearchEngine's job.
"""

from __future__ import annotations

import os
import re
from typing import List, Optional

from solid_cli.core.search_service import DocumentWriter, ResearchDocument


def _topic_dir_name(topic: str) -> str:
    """Derive a directory name from a topic string."""
    slug = topic.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    return re.sub(r"-+", "-", slug).strip("-")[:80]


class FileDocumentWriter(DocumentWriter):
    """Writes research documents as .md files under a base directory."""

    def __init__(self, base_dir: str) -> None:
        self._base_dir = base_dir

    def write(self, document: ResearchDocument) -> str:
        topic_dir = os.path.join(
            self._base_dir, _topic_dir_name(document.topic),
        )
        os.makedirs(topic_dir, exist_ok=True)

        path = os.path.join(topic_dir, document.filename)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(document.content)
        return path

    def list_existing(self, topic: Optional[str] = None) -> List[str]:
        """List all .md files, optionally scoped to a topic sub-directory."""
        if topic:
            search_dir = os.path.join(
                self._base_dir, _topic_dir_name(topic),
            )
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
        """Read and return the full text content of a document by path."""
        # Accept both absolute and relative-to-base paths
        if not os.path.isabs(path):
            path = os.path.join(self._base_dir, path)
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()

    def list_topics(self) -> List[str]:
        """Return a list of all topic directory names in the knowledge base."""
        if not os.path.isdir(self._base_dir):
            return []
        return sorted(
            d for d in os.listdir(self._base_dir)
            if os.path.isdir(os.path.join(self._base_dir, d))
        )
