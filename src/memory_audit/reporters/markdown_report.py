from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, TextIO

from memory_audit import __version__
from memory_audit.models import Finding, ScanStats

WHAT_TO_DO = """\
## What to do with this report

Compressions are phrases where the AI wrote a claim about you that went beyond what you  \
stated or what is verifiable. Read each finding in context. For each one, decide:

1. **I did say this.** Add `[USER-STATED]` to the line or `user_stated: true` to the  \
file's frontmatter. Re-run the scan.
2. **I did not say this.** Edit the memory file. Remove the compression, or replace it  \
with the observation it was based on.
3. **It's a useful inference the AI should keep but flag.** Prepend  \
`[INFERRED - NOT CONFIRMED]` to the line.

memory-audit will skip lines tagged with any of these on the next run.
"""


class MarkdownReporter:
    name = "markdown"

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
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        out.write("# memory-audit report\n\n")
        out.write(f"Generated: {ts}  \n")
        out.write(f"Tool: memory-audit v{__version__}  \n")
        if self._scanned_path:
            out.write(f"Path scanned: `{self._scanned_path}`  \n")
        if self._detectors_used:
            out.write(f"Detectors: {', '.join(self._detectors_used)}  \n")
        if self._classifier_info:
            out.write(
                f"Classifier: {self._classifier_info.get('provider')}/"
                f"{self._classifier_info.get('model')} "
                f"(prompt {self._classifier_info.get('prompt_version')})  \n"
            )
        out.write(
            f"Files scanned: {stats.files_scanned} | "
            f"Paragraphs classified: {stats.paragraphs_classified}  \n"
        )
        out.write(f"Redacted: {'true' if self._redacted else 'false'}  \n\n")

        if stats.warnings:
            out.write("## Warnings\n\n")
            for w in stats.warnings:
                out.write(f"- {w}\n")
            out.write("\n")

        if not findings:
            out.write("## Summary\n\nNo findings.\n")
            return

        by_file: dict[str, list[Finding]] = defaultdict(list)
        for f in findings:
            by_file[f.file].append(f)
        counts: dict[str, int] = {"high": 0, "medium": 0, "low": 0}
        for f in findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        categories: dict[str, int] = defaultdict(int)
        for f in findings:
            categories[f.category] += 1

        out.write("## Summary\n\n")
        out.write(f"- {len(findings)} findings across {len(by_file)} files\n")
        out.write(
            f"- {counts['high']} HIGH, {counts['medium']} MEDIUM, "
            f"{counts['low']} LOW\n"
        )
        out.write(
            "- Categories: "
            + ", ".join(f"{v} {k}" for k, v in sorted(categories.items()))
            + "\n\n"
        )

        out.write("## Findings\n\n")
        for file in sorted(by_file):
            out.write(f"### {file}\n\n")
            for f in sorted(by_file[file], key=lambda x: (x.line, x.rule_id)):
                out.write(
                    f"**Line {f.line} - {f.severity.upper()} - {f.rule_id}**\n"
                )
                out.write(f"> {f.excerpt}\n\n")
                out.write(f"*{f.rationale}.*\n\n")

        out.write(WHAT_TO_DO)
