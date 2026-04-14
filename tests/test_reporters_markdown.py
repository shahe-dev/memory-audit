import io

from memory_audit.models import Finding, ScanStats
from memory_audit.reporters.markdown_report import MarkdownReporter


def _f() -> Finding:
    return Finding(
        file="a.md", line=9, category="cohort", rule_id="cohort-001",
        severity="high", excerpt="millennial", rationale="Cohort label",
        source_detector="regex",
    )


def test_includes_header_and_findings() -> None:
    buf = io.StringIO()
    MarkdownReporter().render([_f()], ScanStats(files_scanned=1), buf)
    text = buf.getvalue()
    assert "# memory-audit report" in text
    assert "cohort-001" in text
    assert "millennial" in text


def test_what_to_do_section_present() -> None:
    buf = io.StringIO()
    MarkdownReporter().render([_f()], ScanStats(files_scanned=1), buf)
    text = buf.getvalue()
    assert "What to do with this report" in text
    assert "[USER-STATED]" in text
    assert "[INFERRED - NOT CONFIRMED]" in text


def test_redacted_flag_in_header() -> None:
    buf = io.StringIO()
    MarkdownReporter(redacted=True).render([], ScanStats(), buf)
    text = buf.getvalue()
    assert "Redacted: true" in text


def test_warnings_section_when_present() -> None:
    buf = io.StringIO()
    stats = ScanStats(warnings=["skipped classifier"])
    MarkdownReporter().render([], stats, buf)
    assert "skipped classifier" in buf.getvalue()


def test_no_findings_still_writes_header() -> None:
    buf = io.StringIO()
    MarkdownReporter().render([], ScanStats(files_scanned=5), buf)
    text = buf.getvalue()
    assert "# memory-audit report" in text
    assert "No findings" in text
