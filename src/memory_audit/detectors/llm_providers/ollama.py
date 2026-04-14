from __future__ import annotations

import os
from typing import Any, cast

import httpx

from memory_audit.detectors.llm_providers.anthropic import _parse_classifier_json


class OllamaProvider:
    name = "ollama"
    default_model = ""

    def __init__(self, model: str, base_url: str | None = None) -> None:
        if not model:
            raise RuntimeError("Ollama provider requires --model")
        self.model = model
        self._base = base_url or os.environ.get(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        )

    def classify(self, prompt: str) -> dict[str, Any]:
        resp = httpx.post(
            f"{self._base}/api/chat",
            json={
                "model": self.model,
                "stream": False,
                "options": {"temperature": 0},
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=60,
        )
        resp.raise_for_status()
        data = cast(dict[str, Any], resp.json())
        message = cast(dict[str, Any], data["message"])
        text = cast(str, message["content"]).strip()
        return _parse_classifier_json(text)
