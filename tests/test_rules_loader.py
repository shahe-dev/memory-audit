import pytest

from memory_audit.rules_loader import RulesLoadError, load_user_rules


def test_loads_valid_yaml(tmp_path):
    p = tmp_path / "rules.yaml"
    p.write_text("""
- id: custom-001
  category: cohort
  name: Custom label
  pattern: '\\brockstar dev\\b'
  severity: medium
  rationale: Industry stereotype
""".lstrip())
    rules = load_user_rules(p, existing_ids={"cohort-001"})
    assert len(rules) == 1
    assert rules[0].id == "custom-001"
    assert rules[0].severity == "medium"


def test_invalid_regex_raises(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("""
- id: custom-001
  category: cohort
  name: Bad regex
  pattern: '['
  severity: low
  rationale: test
""".lstrip())
    with pytest.raises(RulesLoadError, match="invalid regex"):
        load_user_rules(p, existing_ids=set())


def test_duplicate_id_with_builtin_raises(tmp_path):
    p = tmp_path / "dup.yaml"
    p.write_text("""
- id: cohort-001
  category: cohort
  name: Dup
  pattern: 'x'
  severity: low
  rationale: test
""".lstrip())
    with pytest.raises(RulesLoadError, match="duplicate"):
        load_user_rules(p, existing_ids={"cohort-001"})


def test_unknown_category_raises(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("""
- id: custom-001
  category: unknown
  name: Bad
  pattern: 'x'
  severity: low
  rationale: test
""".lstrip())
    with pytest.raises(RulesLoadError, match="unknown category"):
        load_user_rules(p, existing_ids=set())


def test_unknown_severity_raises(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("""
- id: custom-001
  category: cohort
  name: Bad
  pattern: 'x'
  severity: catastrophic
  rationale: test
""".lstrip())
    with pytest.raises(RulesLoadError, match="invalid severity"):
        load_user_rules(p, existing_ids=set())


def test_missing_field_raises(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("""
- id: custom-001
  category: cohort
  pattern: 'x'
""".lstrip())
    with pytest.raises(RulesLoadError, match="missing field"):
        load_user_rules(p, existing_ids=set())


def test_nonexistent_file_raises(tmp_path):
    with pytest.raises(RulesLoadError, match="not found"):
        load_user_rules(tmp_path / "nope.yaml", existing_ids=set())


def test_malformed_yaml_raises(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text(":\n  - broken")
    with pytest.raises(RulesLoadError, match="YAML"):
        load_user_rules(p, existing_ids=set())


def test_non_list_yaml_raises(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("just: a mapping\n")
    with pytest.raises(RulesLoadError, match="list"):
        load_user_rules(p, existing_ids=set())
