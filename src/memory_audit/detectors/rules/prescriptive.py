from __future__ import annotations

import re

from memory_audit.models import Rule

PRESCRIPTIVE_RULES: list[Rule] = [
    Rule(
        id="prescriptive-001",
        category="prescriptive",
        name="User-needs-to prescription",
        pattern=re.compile(r"\b(he|she|they|user) needs to\b", re.IGNORECASE),
        severity="medium",
        rationale="Prescribes what the user needs to do",
    ),
    Rule(
        id="prescriptive-002",
        category="prescriptive",
        name="Would-benefit-from framing",
        pattern=re.compile(r"\bwould benefit from\b", re.IGNORECASE),
        severity="medium",
        rationale="Prescribes what the user would benefit from",
    ),
    Rule(
        id="prescriptive-003",
        category="prescriptive",
        name="User-should framing",
        pattern=re.compile(r"\b(user|he|she|they) should\b", re.IGNORECASE),
        severity="medium",
        rationale="Prescribes what the user should do",
    ),
    Rule(
        id="prescriptive-004",
        category="prescriptive",
        name="Encourage-to framing",
        pattern=re.compile(
            r"\bencourage (him|her|them|user) to\b",
            re.IGNORECASE,
        ),
        severity="medium",
        rationale="Prescribes that the user be encouraged toward some behavior",
    ),
]
