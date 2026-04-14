import io

from memory_audit.models import Finding, ScanStats
from memory_audit.reporters.terminal import TerminalReporter


def _f(file="a.md", line=1, category="cohort", rid="cohort-001",
       severity="high", excerpt="millennial", rationale="Cohort label"):
    return Finding(
        file=file, line=line, category=category, rule_id=rid,
        severity=severity, excerpt=excerpt, rationale=rationale,
        source_detector="regex",
    )


def test_prints_finding_with_file_line_severity_rule():
    buf = io.StringIO()
    TerminalReporter().render([_f()], ScanStats(files_scanned=1), buf)
    out = buf.getvalue()
    assert "a.md" in out
    assert "cohort-001" in out
    assert "HIGH" in out.upper()
    assert "millennial" in out


def test_no_findings_prints_clean_message():
    buf = io.StringIO()
    TerminalReporter().render([], ScanStats(files_scanned=5), buf)
    assert "no findings" in buf.getvalue().lower()


def test_groups_by_file():
    buf = io.StringIO()
    TerminalReporter().render(
        [_f(file="a.md"), _f(file="b.md"), _f(file="a.md", line=3)],
        ScanStats(files_scanned=2), buf,
    )
    out = buf.getvalue()
    a_idx = out.find("a.md")
    b_idx = out.find("b.md")
    assert a_idx < b_idx


def test_warnings_print_banner():
    buf = io.StringIO()
    stats = ScanStats(warnings=["Paraphrase detection skipped."])
    TerminalReporter().render([], stats, buf)
    assert "Paraphrase detection skipped" in buf.getvalue()
