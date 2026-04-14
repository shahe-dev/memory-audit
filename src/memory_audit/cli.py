from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, TextIO

from memory_audit import __version__
from memory_audit.cache import ClassifierCache
from memory_audit.detectors.llm_classifier import PROMPT_VERSION, LLMClassifier
from memory_audit.detectors.llm_providers.anthropic import AnthropicProvider
from memory_audit.detectors.llm_providers.base import LLMProvider
from memory_audit.detectors.llm_providers.ollama import OllamaProvider
from memory_audit.detectors.llm_providers.openai import OpenAIProvider
from memory_audit.detectors.regex_rules import RegexDetector
from memory_audit.detectors.rules import BUILT_IN_RULES
from memory_audit.models import Finding, Rule, ScanStats
from memory_audit.redact import redact_findings
from memory_audit.reporters.json_report import JSONReporter
from memory_audit.reporters.markdown_report import MarkdownReporter
from memory_audit.reporters.terminal import TerminalReporter
from memory_audit.rules_loader import RulesLoadError, load_user_rules
from memory_audit.sources.claude_code import ClaudeCodeSource

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2}
DEFAULT_SCAN_PATH = Path.home() / ".claude" / "projects"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="memory-audit",
        description=(
            "Audit AI memory files for compression patterns that fabricate "
            "claims about the user."
        ),
    )
    p.add_argument("path", nargs="?", default=None,
                   help=f"Path to scan (default: {DEFAULT_SCAN_PATH})")
    p.add_argument("--json", action="store_true", dest="json_out")
    p.add_argument("--format", choices=["terminal", "json"], default=None)
    p.add_argument("--report", type=Path, default=None,
                   help="Write markdown report to PATH")
    p.add_argument("--redact", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--rules", type=Path, default=None)
    p.add_argument("--rules-only", action="store_true")
    p.add_argument("--disable", action="append", default=[], metavar="RULE_ID")
    p.add_argument("--regex-only", action="store_true")
    p.add_argument("--severity", choices=["high", "medium", "low"], default=None)
    p.add_argument("--fail-on", choices=["high", "medium", "low"], default="low",
                   help="Minimum severity that triggers exit code 1 (default: low)")
    p.add_argument("--provider",
                   choices=["anthropic", "openai", "ollama"], default=None)
    p.add_argument("--model", default=None)
    p.add_argument("--no-cache", action="store_true")
    p.add_argument("--version", action="version",
                   version=f"memory-audit {__version__}")
    return p


def main(argv: list[str] | None = None,
         stdout: TextIO | None = None,
         stderr: TextIO | None = None) -> int:
    stdout = stdout or sys.stdout
    stderr = stderr or sys.stderr
    args = build_parser().parse_args(argv)

    scan_path = Path(args.path) if args.path else DEFAULT_SCAN_PATH
    if not scan_path.exists():
        print(f"error: path not found: {scan_path}", file=stderr)
        return 2

    try:
        rules = _build_rules(args)
    except RulesLoadError as e:
        print(f"error: {e}", file=stderr)
        return 2

    stats = ScanStats()
    source = ClaudeCodeSource()
    try:
        files = source.load(scan_path)
    except FileNotFoundError as e:
        print(f"error: {e}", file=stderr)
        return 2
    stats.files_scanned = len(files)

    regex_det = RegexDetector(rules, disabled_ids=set(args.disable))
    regex_findings = regex_det.scan(files)

    classifier_findings: list[Finding] = []
    classifier_info: dict[str, Any] | None = None
    detectors_used = ["regex"]

    if not args.regex_only:
        provider, provider_err = _select_provider(args)
        if provider is None:
            stats.warnings.append(provider_err or _default_banner())
        else:
            cache_dir = Path.home() / ".cache" / "memory-audit"
            cache = ClassifierCache(cache_dir, enabled=not args.no_cache)
            classifier = LLMClassifier(
                provider, cache, stats=stats,
                verbose=args.verbose, stderr=stderr,
            )
            classifier_findings = classifier.scan(files, prior_findings=regex_findings)
            classifier_info = {
                "provider": provider.name,
                "model": provider.model,
                "prompt_version": PROMPT_VERSION,
            }
            detectors_used.append("llm-classifier")
    else:
        stats.warnings.append(_default_banner())

    all_findings = regex_findings + classifier_findings
    visible_findings = all_findings
    if args.severity:
        threshold = SEVERITY_ORDER[args.severity]
        visible_findings = [
            f for f in visible_findings if SEVERITY_ORDER[f.severity] >= threshold
        ]

    display_findings = redact_findings(visible_findings) if args.redact else visible_findings

    fmt = args.format or ("json" if args.json_out else "terminal")
    if fmt == "json":
        reporter = JSONReporter(
            redacted=args.redact,
            scanned_path=str(scan_path),
            detectors_used=detectors_used,
            classifier_info=classifier_info,
        )
        reporter.render(display_findings, stats, stdout)
    else:
        TerminalReporter(quiet=args.quiet).render(display_findings, stats, stdout)

    if args.report:
        with args.report.open("w", encoding="utf-8") as fh:
            MarkdownReporter(
                redacted=args.redact,
                scanned_path=str(scan_path),
                detectors_used=detectors_used,
                classifier_info=classifier_info,
            ).render(display_findings, stats, fh)

    fail_threshold = SEVERITY_ORDER[args.fail_on]
    triggered = [f for f in all_findings
                 if SEVERITY_ORDER[f.severity] >= fail_threshold]
    return 1 if triggered else 0


def _build_rules(args: argparse.Namespace) -> list[Rule]:
    if args.rules_only and not args.rules:
        raise RulesLoadError("--rules-only requires --rules PATH")
    built_in = list(BUILT_IN_RULES)
    if args.rules:
        existing: set[str] = set()
        if not args.rules_only:
            existing = {r.id for r in built_in}
        user_rules = load_user_rules(args.rules, existing_ids=existing)
        return user_rules if args.rules_only else built_in + user_rules
    return built_in


def _select_provider(
    args: argparse.Namespace,
) -> tuple[LLMProvider | None, str | None]:
    if args.provider == "anthropic" or (
        args.provider is None and os.environ.get("ANTHROPIC_API_KEY")
    ):
        try:
            return AnthropicProvider(model=args.model), None
        except RuntimeError as e:
            return None, str(e)
    if args.provider == "openai" or (
        args.provider is None and os.environ.get("OPENAI_API_KEY")
    ):
        try:
            return OpenAIProvider(model=args.model), None
        except RuntimeError as e:
            return None, str(e)
    if args.provider == "ollama":
        if not args.model:
            return None, "ollama provider requires --model"
        try:
            return OllamaProvider(model=args.model), None
        except RuntimeError as e:
            return None, str(e)
    return None, None


def _default_banner() -> str:
    return (
        "Paraphrase detection skipped. This scan catches trigger-word patterns only. "
        "Subtle compressions will not be flagged. Re-run with "
        "--provider anthropic (ANTHROPIC_API_KEY) or --provider ollama for full coverage."
    )


if __name__ == "__main__":
    sys.exit(main())
