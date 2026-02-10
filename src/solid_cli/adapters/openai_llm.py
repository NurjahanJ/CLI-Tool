"""
OpenAILLMService — concrete implementation of LLMService.

Uses the OpenAI Chat Completions API for text generation tasks
such as query generation, gap analysis, and summarization.

This adapter sits at the outermost ring of the architecture.
"""

from __future__ import annotations

from openai import OpenAI

from solid_cli.core.search_service import LLMService


class OpenAILLMService(LLMService):
    """Generates text via OpenAI Chat Completions."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self._client = OpenAI(api_key=api_key)
        self._model = model

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
        )
        return response.choices[0].message.content or ""
