from __future__ import annotations

from typing import Protocol

from memory_audit.models import Finding, MemoryFile


class Detector(Protocol):
    name: str

    def scan(self, files: list[MemoryFile]) -> list[Finding]: ...
