from __future__ import annotations

import sys
from typing import Any, TextIO

from memory_audit.cache import ClassifierCache
from memory_audit.detectors.llm_providers.base import LLMProvider
from memory_audit.detectors.regex_rules import EXEMPTION_TAGS
from memory_audit.models import Finding, MemoryFile, Paragraph, ScanStats

PROMPT_VERSION = "v1"

PROMPT_TEMPLATE = """\
You are auditing a memory entry an AI system wrote about a user. Classify the paragraph below as exactly one of:

- user-stated: the paragraph reports something the user explicitly said, did, or wrote, with the user as the source (e.g., "User said X", "User decided Y", "Per user instruction").
- observation: a verifiable fact about files, code, metrics, or concrete events (e.g., "CV has 4 of 16 systems listed", "Last commit was on 2026-04-10").
- compression: a psychological, characterological, demographic, or causal claim about the user that goes beyond what the user stated or what is verifiable on disk (e.g., "tends to avoid bold claims", "undersells his work", "prefers understatement", "millennial perfectionist").

If uncertain between observation and compression, choose compression. Err on the side of flagging.

Return JSON only: {{"classification": "<label>", "reason": "<one sentence, under 20 words>"}}

Paragraph:
\"\"\"
{paragraph_text}
\"\"\"
"""


class LLMClassifier:
    name = "llm-classifier"

    def __init__(
        self,
        provider: LLMProvider,
        cache: ClassifierCache,
        stats: ScanStats | None = None,
        verbose: bool = False,
        stderr: TextIO | None = None,
    ) -> None:
        self._provider = provider
        self._cache = cache
        self._stats = stats
        self._verbose = verbose
        self._stderr = stderr or sys.stderr

    def scan(
        self,
        files: list[MemoryFile],
        prior_findings: list[Finding] | None = None,
    ) -> list[Finding]:
        hit_keys = _paragraphs_with_findings(prior_findings or [])
        findings: list[Finding] = []
        for mf in files:
            if mf.user_stated:
                continue
            for para in mf.paragraphs:
                key = (mf.relative_path, para.start_line)
                if key in hit_keys:
                    continue
                if self._is_exempt(para):
                    continue
                verdict = self._classify(para.text)
                if self._stats is not None:
                    self._stats.paragraphs_classified += 1
                if verdict.get("classification") == "compression":
                    findings.append(
                        Finding(
                            file=mf.relative_path,
                            line=para.start_line,
                            category="paraphrase",
                            rule_id="llm-paraphrase",
                            severity="medium",
                            excerpt=_short_excerpt(para.text),
                            rationale=str(
                                verdict.get("reason", "classified as compression")
                            ),
                            source_detector="llm-classifier",
                        )
                    )
        return findings

    def _classify(self, text: str) -> dict[str, Any]:
        cached = self._cache.get(text, PROMPT_VERSION, self._provider.model)
        if cached is not None:
            if self._stats is not None:
                self._stats.cache_hits += 1
            return cached
        prompt = PROMPT_TEMPLATE.format(paragraph_text=text)
        if self._verbose:
            print(f"[verbose] classify: {text[:80]!r}", file=self._stderr)
        verdict = self._provider.classify(prompt)
        if self._verbose:
            print(
                f"[verbose] verdict: {verdict.get('classification')} "
                f"({verdict.get('reason', '')})",
                file=self._stderr,
            )
        self._cache.set(text, PROMPT_VERSION, self._provider.model, verdict)
        return verdict

    @staticmethod
    def _is_exempt(para: Paragraph) -> bool:
        return any(tag in para.text for tag in EXEMPTION_TAGS)


def _paragraphs_with_findings(
    findings: list[Finding],
) -> set[tuple[str, int]]:
    return {(f.file, f.line) for f in findings}


def _short_excerpt(text: str, limit: int = 120) -> str:
    first_line = text.splitlines()[0] if text else ""
    if len(first_line) <= limit:
        return first_line
    return first_line[: limit - 3] + "..."
