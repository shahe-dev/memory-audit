from __future__ import annotations

import os
from typing import Any, cast

import httpx

from memory_audit.detectors.llm_providers.anthropic import _parse_classifier_json


class OpenAIProvider:
    name = "openai"
    default_model = "gpt-4o-mini"

    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY not set")
        self._key = key
        self.model = model or self.default_model

    def classify(self, prompt: str) -> dict[str, Any]:
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self._key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "temperature": 0,
                "max_tokens": 200,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = cast(dict[str, Any], resp.json())
        choices = cast(list[dict[str, Any]], data["choices"])
        message = cast(dict[str, Any], choices[0]["message"])
        text = cast(str, message["content"]).strip()
        return _parse_classifier_json(text)
