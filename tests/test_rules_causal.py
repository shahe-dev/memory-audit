import pytest

from memory_audit.detectors.rules.causal_psychology import CAUSAL_RULES


def rule_by_id(rid):
    return next(r for r in CAUSAL_RULES if r.id == rid)


@pytest.mark.parametrize("text,rule_id", [
    ("undersells because of his perfectionism", "causal-001"),
    ("due to her anxiety", "causal-001"),
    ("his tendency to avoid bold claims", "causal-002"),
    ("the user's pattern of underselling", "causal-002"),
    ("struggles with self-promotion", "causal-003"),
    ("wrestles with imposter feelings", "causal-003"),
    ("driven by fear of rejection", "causal-004"),
    ("motivated by need to prove himself", "causal-004"),
])
def test_causal_matches(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is not None


def test_all_causal_rules_high_severity():
    for r in CAUSAL_RULES:
        assert r.severity == "high"


@pytest.mark.parametrize("text", [
    "The standard pattern of copying only node_modules",
    "A common tendency to over-engineer in new projects",
    "A habit of logging every request",
])
def test_causal_002_does_not_fire_on_technical_pattern_of(text):
    rule = rule_by_id("causal-002")
    assert rule.pattern.search(text) is None
