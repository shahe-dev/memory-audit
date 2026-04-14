from pathlib import Path

import pytest

from memory_audit.models import Finding, MemoryFile, Paragraph, Rule, ScanStats


def test_finding_required_fields():
    f = Finding(
        file="project_portfolio.md",
        line=9,
        category="cohort",
        rule_id="cohort-002",
        severity="high",
        excerpt="millennial perfectionist",
        rationale="Cohort label",
        source_detector="regex",
    )
    assert f.file == "project_portfolio.md"
    assert f.severity == "high"


def test_finding_is_frozen():
    f = Finding(
        file="a.md", line=1, category="cohort", rule_id="cohort-001",
        severity="high", excerpt="x", rationale="y", source_detector="regex",
    )
    with pytest.raises(Exception):  # noqa: B017
        f.line = 2  # type: ignore[misc]


def test_paragraph_holds_text_and_line_range():
    p = Paragraph(text="some text", start_line=5, end_line=7)
    assert p.text == "some text"
    assert p.start_line == 5
    assert p.end_line == 7


def test_memory_file_paragraphs_default_empty():
    mf = MemoryFile(path=Path("a.md"), relative_path="a.md", frontmatter={}, paragraphs=[])
    assert mf.paragraphs == []
    assert mf.frontmatter == {}


def test_memory_file_user_stated_from_frontmatter():
    mf = MemoryFile(
        path=Path("a.md"), relative_path="a.md",
        frontmatter={"user_stated": True}, paragraphs=[],
    )
    assert mf.user_stated is True


def test_memory_file_user_stated_default_false():
    mf = MemoryFile(path=Path("a.md"), relative_path="a.md", frontmatter={}, paragraphs=[])
    assert mf.user_stated is False


def test_rule_compiled_pattern():
    import re
    r = Rule(
        id="cohort-001",
        category="cohort",
        name="Generational label",
        pattern=re.compile(r"\bmillennial\b", re.IGNORECASE),
        severity="high",
        rationale="Cohort label",
    )
    assert r.pattern.search("millennial perfectionist")
    assert r.severity == "high"


def test_scan_stats_zero_default():
    s = ScanStats()
    assert s.files_scanned == 0
    assert s.paragraphs_classified == 0
    assert s.cache_hits == 0
