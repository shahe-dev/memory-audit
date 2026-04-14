from __future__ import annotations

from dataclasses import replace

from memory_audit.models import Finding


def redact_findings(findings: list[Finding]) -> list[Finding]:
    return [replace(f, excerpt=f"[REDACTED: {f.category}]") for f in findings]
