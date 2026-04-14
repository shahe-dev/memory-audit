from memory_audit.models import Finding
from memory_audit.redact import redact_findings


def _f(category: str = "cohort", excerpt: str = "millennial perfectionist") -> Finding:
    return Finding(
        file="x.md", line=1, category=category, rule_id="cohort-001",
        severity="high", excerpt=excerpt, rationale="Cohort label",
        source_detector="regex",
    )


def test_redacts_excerpt_by_category() -> None:
    out = redact_findings([_f()])
    assert out[0].excerpt == "[REDACTED: cohort]"


def test_preserves_other_fields() -> None:
    before = _f()
    after = redact_findings([before])[0]
    assert after.file == before.file
    assert after.line == before.line
    assert after.rule_id == before.rule_id
    assert after.severity == before.severity
    assert after.rationale == before.rationale
    assert after.source_detector == before.source_detector


def test_empty_input_empty_output() -> None:
    assert redact_findings([]) == []
