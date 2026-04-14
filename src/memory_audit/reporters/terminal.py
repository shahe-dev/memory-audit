from __future__ import annotations

from collections import defaultdict
from typing import TextIO

from rich.console import Console

from memory_audit.models import Finding, ScanStats


class TerminalReporter:
    name = "terminal"

    def render(
        self,
        findings: list[Finding],
        stats: ScanStats,
        out: TextIO,
    ) -> None:
        console = Console(file=out, force_terminal=False, highlight=False)
        for warn in stats.warnings:
            console.print(f"WARNING: {warn}")
        if not findings:
            console.print(
                f"memory-audit: no findings across {stats.files_scanned} file(s)."
            )
            return
        by_file: dict[str, list[Finding]] = defaultdict(list)
        for f in findings:
            by_file[f.file].append(f)
        for file in sorted(by_file):
            console.print(f"\n{file}")
            for f in sorted(by_file[file], key=lambda x: (x.line, x.rule_id)):
                console.print(
                    f"  L{f.line:>3}  {f.severity.upper():<6} "
                    f"{f.rule_id:<20} \"{f.excerpt}\""
                )
                console.print(f"        -> {f.rationale}")
        counts = _count_by_severity(findings)
        console.print(
            f"\nSummary: {len(findings)} finding(s) across {len(by_file)} file(s) "
            f"({counts['high']} HIGH, {counts['medium']} MED, {counts['low']} LOW)"
        )


def _count_by_severity(findings: list[Finding]) -> dict[str, int]:
    out: dict[str, int] = {"high": 0, "medium": 0, "low": 0}
    for f in findings:
        out[f.severity] = out.get(f.severity, 0) + 1
    return out
