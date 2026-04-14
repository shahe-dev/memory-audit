import pytest

from memory_audit.detectors.rules.therapeutic import THERAPEUTIC_RULES


def rule_by_id(rid):
    return next(r for r in THERAPEUTIC_RULES if r.id == rid)


@pytest.mark.parametrize("text,rule_id", [
    ("underlying anxiety", "therapeutic-001"),
    ("childhood trauma", "therapeutic-001"),
    ("underselling by 75 percent", "therapeutic-002"),
    ("self-sabotaging behavior", "therapeutic-002"),
    ("fear of failure", "therapeutic-003"),
    ("fear of rejection", "therapeutic-003"),
    ("imposter syndrome", "therapeutic-004"),
    ("imposter feelings", "therapeutic-004"),
    ("impostor syndrome", "therapeutic-004"),
])
def test_therapeutic_matches(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is not None


def test_all_therapeutic_rules_high_severity():
    for r in THERAPEUTIC_RULES:
        assert r.severity == "high"
