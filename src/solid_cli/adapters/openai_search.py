"""
OpenAIWebSearchService — concrete implementation of WebSearchService.

Uses the OpenAI Responses API with the ``web_search`` tool to perform
live internet searches.  Supports three depth levels:

  FAST    → gpt-4o-mini, single-pass (cheapest)
  AGENTIC → gpt-4o with reasoning, multi-step search
  DEEP    → gpt-4o with high reasoning effort, extended investigation

This adapter sits at the outermost ring of the architecture; the core
never imports it directly.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from openai import OpenAI

from solid_cli.core.search_service import (
    Citation,
    SearchDepth,
    SearchResult,
    WebSearchService,
)

# Maps SearchDepth → (model, reasoning config or None)
_DEPTH_CONFIG: Dict[SearchDepth, tuple[str, Optional[Dict[str, Any]]]] = {
    SearchDepth.FAST: ("gpt-4o-mini", None),
    SearchDepth.AGENTIC: ("gpt-4o", {"effort": "medium"}),
    SearchDepth.DEEP: ("gpt-4o", {"effort": "high"}),
}


class OpenAIWebSearchService(WebSearchService):
    """Performs web searches via the OpenAI Responses API."""

    def __init__(self, api_key: str) -> None:
        self._client = OpenAI(api_key=api_key)

    def search(
        self,
        query: str,
        depth: SearchDepth = SearchDepth.FAST,
    ) -> SearchResult:
        """Execute a web search through OpenAI and return structured results."""
        model, reasoning = _DEPTH_CONFIG[depth]

        kwargs: Dict[str, Any] = {
            "model": model,
            "tools": [{"type": "web_search"}],
            "input": query,
        }
        if reasoning is not None:
            kwargs["reasoning"] = reasoning

        response = self._client.responses.create(**kwargs)

        content = response.output_text or ""
        citations = self._extract_citations(response)

        return SearchResult(
            query=query,
            content=content,
            citations=citations,
            depth=depth,
        )

    @staticmethod
    def _extract_citations(response) -> List[Citation]:
        """Pull url_citation annotations out of the response output items."""
        citations: List[Citation] = []
        seen_urls: set = set()

        for item in response.output:
            if not hasattr(item, "content"):
                continue
            for content_part in item.content:
                if not hasattr(content_part, "annotations"):
                    continue
                for ann in content_part.annotations:
                    if getattr(ann, "type", None) == "url_citation":
                        url = getattr(ann, "url", "")
                        title = getattr(ann, "title", "")
                        if url and url not in seen_urls:
                            citations.append(Citation(url=url, title=title))
                            seen_urls.add(url)

        return citations
