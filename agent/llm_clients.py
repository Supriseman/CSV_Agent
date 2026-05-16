from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from typing import Any


class LLMClient(ABC):
    @abstractmethod
    def complete_json(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        """Return a JSON object generated from chat-style messages."""


class OpenAIClient(LLMClient):
    def __init__(self, model: str) -> None:
        from openai import OpenAI

        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.model = model

    def complete_json(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or "{}"
        return json.loads(content)


class GeminiClient(LLMClient):
    def __init__(self, model: str) -> None:
        from google import genai
        from google.genai import types

        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.config = types.GenerateContentConfig(response_mime_type="application/json")

    def complete_json(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        response = self.client.models.generate_content(
            model=self.model,
            contents=self._messages_to_prompt(messages),
            config=self.config,
        )
        content = response.text or "{}"
        return json.loads(content)

    @staticmethod
    def _messages_to_prompt(messages: list[dict[str, str]]) -> str:
        parts: list[str] = []
        for message in messages:
            role = message.get("role", "user").upper()
            content = message.get("content", "")
            parts.append(f"{role}:\n{content}")
        return "\n\n".join(parts)


def build_llm_client(provider: str, model: str) -> LLMClient:
    provider = provider.lower().strip()
    if provider == "openai":
        return OpenAIClient(model)
    if provider == "gemini":
        return GeminiClient(model)
    raise ValueError("LLM_PROVIDER must be either 'openai' or 'gemini'.")

