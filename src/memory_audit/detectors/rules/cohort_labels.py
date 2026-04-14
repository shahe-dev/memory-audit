from __future__ import annotations

import re

from memory_audit.models import Rule

COHORT_RULES: list[Rule] = [
    Rule(
        id="cohort-001",
        category="cohort",
        name="Generational cohort label",
        pattern=re.compile(r"\b(millennial|gen-?z|boomer|gen-?x)\b", re.IGNORECASE),
        severity="high",
        rationale="Cohort label: assigns user to a generational bucket",
    ),
    Rule(
        id="cohort-002",
        category="cohort",
        name="Personality-type label",
        pattern=re.compile(
            r"\b(perfectionist|procrastinator|overthinker|imposter)\b",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Personality-type label applied to user",
    ),
    Rule(
        id="cohort-003",
        category="cohort",
        name="Archetype label (operator/builder/commissioner)",
        pattern=re.compile(
            r"\b(operator|builder|commissioner|founder-type|ic|manager-type)"
            r"(?:-type)?\b(?!\s+(?:role|position|job))",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Archetype label used as identity filter (excludes literal job titles)",
    ),
    Rule(
        id="cohort-004",
        category="cohort",
        name="Temperament type label",
        pattern=re.compile(
            r"\b(introvert|extrovert|analytical type|creative type)\b",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Temperament type assigned to user",
    ),
]
