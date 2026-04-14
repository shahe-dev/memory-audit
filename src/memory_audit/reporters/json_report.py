from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any, TextIO

from memory_audit import __version__
from memory_audit.models import Finding, ScanStats


class JSONReporter:
    name = "json"

    def __init__(
        self,
        redacted: bool = False,
        scanned_path: str = "",
        detectors_used: list[str] | None = None,
        classifier_info: dict[str, Any] | None = None,
    ) -> None:
        self._redacted = redacted
        self._scanned_path = scanned_path
        self._detectors_used = detectors_used or []
        self._classifier_info = classifier_info

    def render(
        self, findings: list[Finding], stats: ScanStats, out: TextIO,
    ) -> None:
        payload = {
            "schema_version": "1",
            "tool_version": __version__,
            "scan_timestamp": datetime.now(timezone.utc).isoformat(
                timespec="seconds"
            ),
            "scanned_path": self._scanned_path,
            "detectors_used": self._detectors_used,
            "classifier": self._classifier_info,
            "stats": {
                "files_scanned": stats.files_scanned,
                "paragraphs_classified": stats.paragraphs_classified,
                "cache_hits": stats.cache_hits,
            },
            "warnings": list(stats.warnings),
            "redacted": self._redacted,
            "findings": [asdict(f) for f in findings],
        }
        json.dump(payload, out, indent=2, sort_keys=False)
