"""
Abstractions for web search and research document storage.

These interfaces live in the core — nothing here depends on OpenAI,
the filesystem, or any other infrastructure detail.
(Dependency Inversion Principle)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


# ── Value Objects ────────────────────────────────────────────────────

class SearchDepth(Enum):
    """Controls how thoroughly the search service investigates a query.

    FAST    — single-pass, non-reasoning search (cheapest, fastest).
    AGENTIC — reasoning model manages multi-step search autonomously.
    DEEP    — extended deep-research mode (minutes, hundreds of sources).
    """
    FAST = "fast"
    AGENTIC = "agentic"
    DEEP = "deep"


@dataclass(frozen=True)
class Citation:
    """A single source citation returned by a web search."""
    url: str
    title: str


@dataclass(frozen=True)
class SearchResult:
    """The outcome of a single web search query."""
    query: str
    content: str
    citations: List[Citation] = field(default_factory=list)
    depth: SearchDepth = SearchDepth.FAST


# ── Service Abstractions ────────────────────────────────────────────

class WebSearchService(ABC):
    """Boundary for performing web searches.

    The core knows *what* a search result looks like but never *how*
    the search is performed.  (Dependency Inversion)
    """

    @abstractmethod
    def search(
        self,
        query: str,
        depth: SearchDepth = SearchDepth.FAST,
    ) -> SearchResult:
        """Execute a web search and return structured results."""


class LLMService(ABC):
    """Boundary for large-language-model text generation.

    Keeps the core decoupled from any specific LLM provider.
    (Interface Segregation — this is *only* about text generation,
    not search or embeddings.)
    """

    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate text given a system and user prompt."""


# ── Document Value Objects & Writer ─────────────────────────────────

@dataclass(frozen=True)
class ResearchDocument:
    """A finished research document ready to be persisted."""
    topic: str
    filename: str
    content: str


class DocumentWriter(ABC):
    """Boundary for persisting research documents.

    Single Responsibility: knows only *how* to write a document,
    not *what* to write or *when*.
    """

    @abstractmethod
    def write(self, document: ResearchDocument) -> str:
        """Persist the document.  Returns the path/location written to."""

    @abstractmethod
    def list_existing(self, topic: Optional[str] = None) -> List[str]:
        """List previously written document paths, optionally filtered by topic."""

    @abstractmethod
    def read_document(self, path: str) -> str:
        """Read and return the full text content of a document by path."""

    @abstractmethod
    def list_topics(self) -> List[str]:
        """Return a list of all topic directory names in the knowledge base."""
