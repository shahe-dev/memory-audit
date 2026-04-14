from __future__ import annotations

from memory_audit.models import Finding, MemoryFile, Paragraph, Rule

EXEMPTION_TAGS = (
    "[USER-STATED]",
    "[INFERRED - NOT CONFIRMED]",
    "[INFERRED \u2014 NOT CONFIRMED",  # em-dash variant (matches with or without trailing colon)
)


class RegexDetector:
    name = "regex"

    def __init__(self, rules: list[Rule], disabled_ids: set[str] | None = None) -> None:
        self._rules = [r for r in rules if not disabled_ids or r.id not in disabled_ids]

    def scan(self, files: list[MemoryFile]) -> list[Finding]:
        findings: list[Finding] = []
        for mf in files:
            if mf.user_stated:
                continue
            for para in mf.paragraphs:
                if self._is_exempt(para):
                    continue
                findings.extend(self._scan_paragraph(mf, para))
        return findings

    @staticmethod
    def _is_exempt(para: Paragraph) -> bool:
        return any(tag in para.text for tag in EXEMPTION_TAGS)

    def _scan_paragraph(self, mf: MemoryFile, para: Paragraph) -> list[Finding]:
        out: list[Finding] = []
        for rule in self._rules:
            for match in rule.pattern.finditer(para.text):
                line_offset = para.text[: match.start()].count("\n")
                out.append(
                    Finding(
                        file=mf.relative_path,
                        line=para.start_line + line_offset,
                        category=rule.category,
                        rule_id=rule.id,
                        severity=rule.severity,
                        excerpt=match.group(0),
                        rationale=rule.rationale,
                        source_detector="regex",
                    )
                )
        return out
