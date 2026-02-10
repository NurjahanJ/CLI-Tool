"""
Abstractions for multimodal review and feedback.

These interfaces live in the core — nothing here depends on Gemini,
the filesystem, or any other infrastructure detail.
(Dependency Inversion Principle)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional


class MediaType(Enum):
    """The type of media being reviewed."""
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"


@dataclass(frozen=True)
class ReviewRequest:
    """A request to review a piece of media."""
    media_type: MediaType
    file_path: Optional[str] = None
    text_content: Optional[str] = None
    prompt: str = "Provide a detailed quality review of this content."


@dataclass(frozen=True)
class ReviewResult:
    """The outcome of a review."""
    media_type: MediaType
    source: str
    review_text: str
    prompt_used: str


class ReviewService(ABC):
    """Boundary for multimodal content review.

    The core knows *what* a review looks like but never *how*
    the review is performed.  (Dependency Inversion)
    """

    @abstractmethod
    def review(self, request: ReviewRequest) -> ReviewResult:
        """Review content and return structured feedback."""


@dataclass(frozen=True)
class FeedbackDocument:
    """A finished feedback document ready to be persisted."""
    category: str
    filename: str
    content: str


class FeedbackWriter(ABC):
    """Boundary for persisting feedback documents.

    Single Responsibility: knows only *how* to write/read feedback,
    not *what* to write or *when*.
    """

    @abstractmethod
    def write(self, document: FeedbackDocument) -> str:
        """Persist the feedback document. Returns the path written to."""

    @abstractmethod
    def list_existing(self, category: Optional[str] = None) -> List[str]:
        """List feedback document paths, optionally filtered by category."""

    @abstractmethod
    def read_document(self, path: str) -> str:
        """Read and return the full text of a feedback document."""

    @abstractmethod
    def list_categories(self) -> List[str]:
        """Return all feedback category directory names."""
