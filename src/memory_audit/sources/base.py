from __future__ import annotations

from pathlib import Path
from typing import Protocol

from memory_audit.models import MemoryFile


class Source(Protocol):
    name: str

    def load(self, path: Path) -> list[MemoryFile]: ...
