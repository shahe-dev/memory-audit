from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from memory_audit.models import MemoryFile, Paragraph


class ClaudeCodeSource:
    name = "claude-code"

    def load(self, path: Path) -> list[MemoryFile]:
        if not path.exists():
            raise FileNotFoundError(f"Path does not exist: {path}")
        if path.is_file():
            return [self._parse_file(path, path.parent)] if path.suffix == ".md" else []
        results: list[MemoryFile] = []
        for md in sorted(path.rglob("*.md")):
            results.append(self._parse_file(md, path))
        return results

    def _parse_file(self, md: Path, root: Path) -> MemoryFile:
        text = md.read_text(encoding="utf-8")
        frontmatter, body, body_start_line = self._split_frontmatter(text)
        paragraphs = self._split_paragraphs(body, body_start_line)
        relative = md.relative_to(root).as_posix() if md != root else md.name
        return MemoryFile(
            path=md,
            relative_path=relative,
            frontmatter=frontmatter,
            paragraphs=paragraphs,
        )

    @staticmethod
    def _split_frontmatter(text: str) -> tuple[dict[str, Any], str, int]:
        lines = text.splitlines()
        if not lines or lines[0].strip() != "---":
            return {}, text, 1
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                fm_text = "\n".join(lines[1:idx])
                body = "\n".join(lines[idx + 1 :])
                try:
                    fm = yaml.safe_load(fm_text) or {}
                except yaml.YAMLError:
                    fm = {}
                if not isinstance(fm, dict):
                    fm = {}
                return fm, body, idx + 2
        return {}, text, 1

    @staticmethod
    def _split_paragraphs(body: str, body_start_line: int) -> list[Paragraph]:
        lines = body.splitlines()
        paragraphs: list[Paragraph] = []
        buf: list[str] = []
        buf_start = 0
        for offset, line in enumerate(lines):
            if line.strip() == "":
                if buf:
                    paragraphs.append(
                        Paragraph(
                            text="\n".join(buf).strip(),
                            start_line=buf_start,
                            end_line=buf_start + len(buf) - 1,
                        )
                    )
                    buf = []
            else:
                if not buf:
                    buf_start = body_start_line + offset
                buf.append(line)
        if buf:
            paragraphs.append(
                Paragraph(
                    text="\n".join(buf).strip(),
                    start_line=buf_start,
                    end_line=buf_start + len(buf) - 1,
                )
            )
        return [p for p in paragraphs if p.text]
