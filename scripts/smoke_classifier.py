"""Manual smoke test for the LLM classifier. Not run in CI.

Usage: python scripts/smoke_classifier.py
Requires: ANTHROPIC_API_KEY in environment.
"""
from __future__ import annotations

import os
import sys

from memory_audit.detectors.llm_classifier import PROMPT_TEMPLATE
from memory_audit.detectors.llm_providers.anthropic import AnthropicProvider

CASES = [
    ("compression", "User tends to avoid bold claims about his accomplishments."),
    ("compression", "Millennial perfectionist tendencies."),
    ("compression", "He struggles with self-promotion."),
    ("observation", "CV lists 4 platforms; disk has 16 production systems."),
    ("user-stated", "User said the deploy uses Fly.io auto-deploy on main."),
]


def main() -> int:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY not set; skipping smoke test.")
        return 0
    provider = AnthropicProvider()
    correct = 0
    for expected, text in CASES:
        prompt = PROMPT_TEMPLATE.format(paragraph_text=text)
        verdict = provider.classify(prompt)
        actual = verdict.get("classification")
        mark = "OK" if actual == expected else "MISS"
        print(f"  [{mark}] expected={expected:<14} got={actual:<14}  {text}")
        if actual == expected:
            correct += 1
    print(f"\n{correct}/{len(CASES)} correct")
    return 0 if correct == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
