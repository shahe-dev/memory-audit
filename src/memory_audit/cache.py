from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, cast


class ClassifierCache:
    def __init__(self, cache_dir: Path, enabled: bool = True) -> None:
        self._dir = cache_dir
        self._enabled = enabled
        if enabled:
            cache_dir.mkdir(parents=True, exist_ok=True)

    def _key_path(self, text: str, prompt_version: str, model: str) -> Path:
        h = hashlib.sha256(
            f"{prompt_version}|{model}|{text}".encode()
        ).hexdigest()[:16]
        return self._dir / f"{h}.json"

    def get(self, text: str, prompt_version: str, model: str) -> dict[str, Any] | None:
        if not self._enabled:
            return None
        p = self._key_path(text, prompt_version, model)
        if not p.exists():
            return None
        try:
            return cast(dict[str, Any], json.loads(p.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            return None

    def set(
        self, text: str, prompt_version: str, model: str, value: dict[str, Any]
    ) -> None:
        if not self._enabled:
            return
        p = self._key_path(text, prompt_version, model)
        p.write_text(json.dumps(value), encoding="utf-8")
