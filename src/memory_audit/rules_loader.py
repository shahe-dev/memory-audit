from __future__ import annotations

import re
from pathlib import Path

import yaml

from memory_audit.models import Rule

VALID_CATEGORIES = {"cohort", "causal", "prescriptive", "therapeutic"}
VALID_SEVERITIES = {"high", "medium", "low"}
REQUIRED_FIELDS = {"id", "category", "name", "pattern", "severity", "rationale"}


class RulesLoadError(Exception):
    pass


def load_user_rules(path: Path, existing_ids: set[str]) -> list[Rule]:
    if not path.exists():
        raise RulesLoadError(f"Rules file not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise RulesLoadError(f"Invalid YAML in {path}: {e}") from e

    if not isinstance(data, list):
        raise RulesLoadError(f"Rules file must be a list at top level: {path}")

    rules: list[Rule] = []
    seen_ids: set[str] = set()
    for idx, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise RulesLoadError(f"Rule {idx} is not a mapping in {path}")
        missing = REQUIRED_FIELDS - set(entry.keys())
        if missing:
            raise RulesLoadError(
                f"Rule {idx} missing field(s) {sorted(missing)} in {path}"
            )
        rid = str(entry["id"])
        if rid in existing_ids or rid in seen_ids:
            raise RulesLoadError(f"Rule '{rid}' is a duplicate id in {path}")
        category = str(entry["category"])
        if category not in VALID_CATEGORIES:
            raise RulesLoadError(
                f"Rule '{rid}' has unknown category '{category}' in {path}"
            )
        severity = str(entry["severity"])
        if severity not in VALID_SEVERITIES:
            raise RulesLoadError(
                f"Rule '{rid}' has invalid severity '{severity}' in {path}"
            )
        try:
            pattern = re.compile(str(entry["pattern"]), re.IGNORECASE)
        except re.error as e:
            raise RulesLoadError(
                f"Rule '{rid}' has invalid regex: {e} in {path}"
            ) from e
        rules.append(
            Rule(
                id=rid,
                category=category,
                name=str(entry["name"]),
                pattern=pattern,
                severity=severity,
                rationale=str(entry["rationale"]),
            )
        )
        seen_ids.add(rid)
    return rules
