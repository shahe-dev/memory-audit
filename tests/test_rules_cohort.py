import pytest

from memory_audit.detectors.rules.cohort_labels import COHORT_RULES


def rule_by_id(rid):
    return next(r for r in COHORT_RULES if r.id == rid)


@pytest.mark.parametrize("text,rule_id", [
    ("millennial perfectionist tendencies", "cohort-001"),
    ("GenZ user", "cohort-001"),
    ("Gen-Z user", "cohort-001"),
    ("boomer sensibility", "cohort-001"),
    ("perfectionist tendencies", "cohort-002"),
    ("imposter feelings", "cohort-002"),
    ("he's an operator, not a commissioner", "cohort-003"),
    ("builder-type mindset", "cohort-003"),
    ("analytical type", "cohort-004"),
    ("introvert personality", "cohort-004"),
])
def test_cohort_matches(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is not None


@pytest.mark.parametrize("text,rule_id", [
    ("operator role", "cohort-003"),
    ("commissioner position", "cohort-003"),
    ("builder job description", "cohort-003"),
])
def test_cohort_003_excludes_literal_job_titles(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is None


def test_all_cohort_rules_are_high_severity():
    for r in COHORT_RULES:
        assert r.severity == "high"


def test_all_cohort_rules_have_unique_ids():
    ids = [r.id for r in COHORT_RULES]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("text", [
    "Scale AI Applied AI Engineer IC London",
    "IC twin of 017",
    "IC role preferred",
    "individual contributor",
])
def test_cohort_003_no_longer_flags_ic(text):
    rule = rule_by_id("cohort-003")
    assert rule.pattern.search(text) is None
