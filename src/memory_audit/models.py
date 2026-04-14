from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Finding:
    file: str
    line: int
    category: str
    rule_id: str
    severity: str
    excerpt: str
    rationale: str
    source_detector: str


@dataclass(frozen=True)
class Paragraph:
    text: str
    start_line: int
    end_line: int


@dataclass
class MemoryFile:
    path: Path
    relative_path: str
    frontmatter: dict[str, Any]
    paragraphs: list[Paragraph]

    @property
    def user_stated(self) -> bool:
        return bool(self.frontmatter.get("user_stated", False))


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    name: str
    pattern: re.Pattern[str]
    severity: str
    rationale: str


@dataclass
class ScanStats:
    files_scanned: int = 0
    paragraphs_classified: int = 0
    cache_hits: int = 0
    warnings: list[str] = field(default_factory=list)
