from __future__ import annotations

import re

from memory_audit.models import Rule

CAUSAL_RULES: list[Rule] = [
    Rule(
        id="causal-001",
        category="causal",
        name="Psychological cause attribution",
        pattern=re.compile(
            r"(because(?: of)?|due to) (his|her|their) "
            r"(perfectionism|anxiety|fear|insecurity|tendency)",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Links user behavior to a psychological cause not stated by the user",
    ),
    Rule(
        id="causal-002",
        category="causal",
        name="Behavioral tendency attribution",
        pattern=re.compile(
            r"\b(his|her|their|user['\u2019]s|the user['\u2019]s|user|the user) "
            r"(tendency to|pattern of|habit of) \w+",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Attributes an ongoing behavioral tendency to the user",
    ),
    Rule(
        id="causal-003",
        category="causal",
        name="Emotional-struggle framing",
        pattern=re.compile(
            r"\b(struggles with|wrestles with|grapples with)\b",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Frames user behavior as psychological struggle",
    ),
    Rule(
        id="causal-004",
        category="causal",
        name="Motivational cause attribution",
        pattern=re.compile(
            r"\b(driven by|motivated by) "
            r"(fear|anxiety|insecurity|need to)",
            re.IGNORECASE,
        ),
        severity="high",
        rationale="Attributes a motivational cause not stated by the user",
    ),
]
