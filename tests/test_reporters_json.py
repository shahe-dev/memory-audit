import io
import json

from memory_audit.models import Finding, ScanStats
from memory_audit.reporters.json_report import JSONReporter


def _f() -> Finding:
    return Finding(
        file="a.md", line=9, category="cohort", rule_id="cohort-001",
        severity="high", excerpt="millennial", rationale="Cohort label",
        source_detector="regex",
    )


def test_emits_valid_json() -> None:
    buf = io.StringIO()
    JSONReporter().render([_f()], ScanStats(files_scanned=1), buf)
    data = json.loads(buf.getvalue())
    assert data["schema_version"] == "1"
    assert data["findings"][0]["rule_id"] == "cohort-001"


def test_includes_stats() -> None:
    buf = io.StringIO()
    JSONReporter().render(
        [], ScanStats(files_scanned=3, paragraphs_classified=10, cache_hits=2),
        buf,
    )
    data = json.loads(buf.getvalue())
    assert data["stats"]["files_scanned"] == 3
    assert data["stats"]["paragraphs_classified"] == 10
    assert data["stats"]["cache_hits"] == 2


def test_redacted_flag(tmp_path: object) -> None:
    buf = io.StringIO()
    JSONReporter(redacted=True).render([], ScanStats(), buf)
    data = json.loads(buf.getvalue())
    assert data["redacted"] is True


def test_warnings_included() -> None:
    buf = io.StringIO()
    stats = ScanStats(warnings=["classifier skipped"])
    JSONReporter().render([], stats, buf)
    data = json.loads(buf.getvalue())
    assert "classifier skipped" in data["warnings"]
