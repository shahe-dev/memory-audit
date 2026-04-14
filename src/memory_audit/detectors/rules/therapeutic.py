from __future__ import annotations

import re

from memory_audit.models import Rule

THERAPEUTIC_RULES: list[Rule] = [
    Rule(
        id="therapeutic-001",
        category="therapeutic",
        name="Clinical emotional vocabulary",
        pattern=re.compile(
            r"\b(anxiety|depression|trauma|insecurity)\b",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Clinical/therapeutic vocabulary applied to user",
    ),
    Rule(
        id="therapeutic-002",
        category="therapeutic",
        name="Underselling / self-sabotage framing",
        pattern=re.compile(
            r"\b(underselling|overselling|self-sabotag\w+)\b",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Therapeutic framing of user behavior",
    ),
    Rule(
        id="therapeutic-003",
        category="therapeutic",
        name="Fear-of framing",
        pattern=re.compile(
            r"\bfear of (failure|success|rejection|judgment)\b",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Fear-of-X framing of user behavior",
    ),
    Rule(
        id="therapeutic-004",
        category="therapeutic",
        name="Imposter-syndrome framing",
        pattern=re.compile(
            r"\b(imposter (syndrome|feelings)|impostor (syndrome|feelings))\b",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Imposter-syndrome framing",
    ),
]
