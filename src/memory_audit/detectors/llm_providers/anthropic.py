from __future__ import annotations

import json
import os
from typing import Any, cast

import httpx


class AnthropicProvider:
    name = "anthropic"
    default_model = "claude-haiku-4-5-20251001"

    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY not set")
        self._key = key
        self.model = model or self.default_model

    def classify(self, prompt: str) -> dict[str, Any]:
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self._key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "max_tokens": 200,
                "temperature": 0,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = cast(dict[str, Any], resp.json())
        content = cast(list[dict[str, Any]], data["content"])
        text = cast(str, content[0]["text"]).strip()
        return _parse_classifier_json(text)


def _parse_classifier_json(text: str) -> dict[str, Any]:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        return {"classification": "observation", "reason": "unparseable response"}
    try:
        return cast(dict[str, Any], json.loads(text[start : end + 1]))
    except json.JSONDecodeError:
        return {"classification": "observation", "reason": "unparseable response"}
