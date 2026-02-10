"""
GeminiReviewService — concrete implementation of ReviewService.

Uses the Google Gemini API (google-genai) to review text, images,
video, and audio files.  Supports the Files API for large media
uploads and multimodal content analysis.

This adapter sits at the outermost ring of the architecture.
"""

from __future__ import annotations

import mimetypes
import os
import time

from google import genai

from solid_cli.core.review_service import (
    MediaType,
    ReviewRequest,
    ReviewResult,
    ReviewService,
)

_MIME_DEFAULTS = {
    MediaType.IMAGE: "image/jpeg",
    MediaType.VIDEO: "video/mp4",
    MediaType.AUDIO: "audio/mpeg",
    MediaType.DOCUMENT: "application/pdf",
    MediaType.TEXT: "text/plain",
}


class GeminiReviewService(ReviewService):
    """Reviews content via the Google Gemini API."""

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash") -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model

    def review(self, request: ReviewRequest) -> ReviewResult:
        if request.media_type == MediaType.TEXT:
            return self._review_text(request)
        else:
            return self._review_file(request)

    def _review_text(self, request: ReviewRequest) -> ReviewResult:
        """Review plain text content without file upload."""
        text = request.text_content or ""
        if request.file_path and os.path.isfile(request.file_path):
            with open(request.file_path, "r", encoding="utf-8") as f:
                text = f.read()

        prompt = f"{request.prompt}\n\n---\n\n{text}"
        response = self._client.models.generate_content(
            model=self._model,
            contents=[prompt],
        )
        return ReviewResult(
            media_type=request.media_type,
            source=request.file_path or "<inline text>",
            review_text=response.text or "",
            prompt_used=request.prompt,
        )

    def _review_file(self, request: ReviewRequest) -> ReviewResult:
        """Upload a file via the Files API and review it."""
        if not request.file_path or not os.path.isfile(request.file_path):
            raise FileNotFoundError(
                f"File not found: {request.file_path}"
            )

        mime_type, _ = mimetypes.guess_type(request.file_path)
        if not mime_type:
            mime_type = _MIME_DEFAULTS.get(request.media_type, "application/octet-stream")

        uploaded = self._client.files.upload(
            file=request.file_path,
            config={"mime_type": mime_type},
        )

        # Wait for file to be processed (videos can take time)
        while uploaded.state and uploaded.state.name == "PROCESSING":
            time.sleep(2)
            uploaded = self._client.files.get(name=uploaded.name)

        response = self._client.models.generate_content(
            model=self._model,
            contents=[request.prompt, uploaded],
        )

        return ReviewResult(
            media_type=request.media_type,
            source=request.file_path,
            review_text=response.text or "",
            prompt_used=request.prompt,
        )
