from pathlib import Path

from memory_audit.detectors.regex_rules import RegexDetector
from memory_audit.detectors.rules import BUILT_IN_RULES
from memory_audit.models import MemoryFile, Paragraph


def make_file(text: str, frontmatter=None, name="x.md") -> MemoryFile:
    paragraphs: list[Paragraph] = []
    buf: list[str] = []
    start = 1
    for i, line in enumerate(text.splitlines(), start=1):
        if line.strip() == "":
            if buf:
                paragraphs.append(Paragraph(
                    text="\n".join(buf).strip(), start_line=start, end_line=i - 1))
                buf = []
        else:
            if not buf:
                start = i
            buf.append(line)
    if buf:
        paragraphs.append(Paragraph(
            text="\n".join(buf).strip(), start_line=start,
            end_line=start + len(buf) - 1))
    return MemoryFile(
        path=Path(name),
        relative_path=name,
        frontmatter=frontmatter or {},
        paragraphs=paragraphs,
    )


def test_flags_cohort_label():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("Shahe has millennial perfectionist tendencies.\n")
    findings = det.scan([mf])
    assert any(f.rule_id == "cohort-001" for f in findings)
    assert any(f.rule_id == "cohort-002" for f in findings)


def test_skips_user_stated_frontmatter():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file(
        "Shahe has millennial perfectionist tendencies.\n",
        frontmatter={"user_stated": True},
    )
    assert det.scan([mf]) == []


def test_skips_paragraph_with_user_stated_tag():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("[USER-STATED] I am a millennial perfectionist.\n")
    assert det.scan([mf]) == []


def test_skips_paragraph_with_inferred_tag():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("[INFERRED - NOT CONFIRMED] millennial perfectionist tendencies\n")
    assert det.scan([mf]) == []


def test_finding_has_correct_line_number():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file(
        "First paragraph clean.\n"
        "\n"
        "Second paragraph has millennial perfectionist.\n"
    )
    findings = [f for f in det.scan([mf]) if f.rule_id == "cohort-001"]
    assert len(findings) == 1
    assert findings[0].line == 3


def test_no_findings_on_clean_text():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("User said the deploy goes to Fly.io.\n")
    assert det.scan([mf]) == []


def test_source_detector_is_regex():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("millennial user\n")
    findings = det.scan([mf])
    assert all(f.source_detector == "regex" for f in findings)


def test_excerpt_is_the_match_text():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("Shahe has millennial tendencies.\n")
    findings = [f for f in det.scan([mf]) if f.rule_id == "cohort-001"]
    assert findings[0].excerpt.lower() == "millennial"


def test_multiple_rules_may_fire_on_same_paragraph():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("millennial perfectionist\n")
    rule_ids = {f.rule_id for f in det.scan([mf])}
    assert "cohort-001" in rule_ids
    assert "cohort-002" in rule_ids


def test_disabled_rule_does_not_fire():
    det = RegexDetector(BUILT_IN_RULES, disabled_ids={"cohort-001"})
    mf = make_file("millennial user\n")
    ids = {f.rule_id for f in det.scan([mf])}
    assert "cohort-001" not in ids


def test_em_dash_inferred_tag_exempts_paragraph():
    det = RegexDetector(BUILT_IN_RULES)
    text = (
        "Baseline first paragraph.\n"
        "\n"
        "[INFERRED \u2014 NOT CONFIRMED: framing the gap as a \"perfectionism "
        "pattern\" was my psychoanalysis.] millennial perfectionist\n"
    )
    mf = make_file(text)
    assert det.scan([mf]) == []


def test_ascii_hyphen_inferred_tag_still_exempts():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("[INFERRED - NOT CONFIRMED] millennial perfectionist\n")
    assert det.scan([mf]) == []
