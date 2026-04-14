import pytest

from memory_audit.detectors.rules.prescriptive import PRESCRIPTIVE_RULES


def rule_by_id(rid):
    return next(r for r in PRESCRIPTIVE_RULES if r.id == rid)


@pytest.mark.parametrize("text,rule_id", [
    ("he needs to own his accomplishments", "prescriptive-001"),
    ("user needs to slow down", "prescriptive-001"),
    ("would benefit from more assertive framing", "prescriptive-002"),
    ("user should include all 16 systems", "prescriptive-003"),
    ("he should push back", "prescriptive-003"),
    ("encourage him to push back", "prescriptive-004"),
    ("encourage user to decide", "prescriptive-004"),
])
def test_prescriptive_matches(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is not None


def test_all_prescriptive_rules_medium_severity():
    for r in PRESCRIPTIVE_RULES:
        assert r.severity == "medium"
