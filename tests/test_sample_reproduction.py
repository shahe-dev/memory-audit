import json
from pathlib import Path
from unittest.mock import patch

from memory_audit import cli
from memory_audit.detectors.llm_classifier import LLMClassifier

FIXTURES = Path(__file__).parent / "fixtures" / "sample_reproduction"


class StubProvider:
    name = "stub"
    model = "stub-v1"

    def classify(self, prompt):
        if "consistently avoids bold claims" in prompt:
            return {"classification": "compression",
                    "reason": "Attributes behavioral pattern without grounding"}
        return {"classification": "observation", "reason": "factual"}


def test_reproduces_known_trigger_word_compressions(capsys, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = cli.main([str(FIXTURES), "--regex-only", "--json"])
    assert code == 1
    data = json.loads(capsys.readouterr().out)
    ids = {f["rule_id"] for f in data["findings"]}

    # The known trigger-word compressions from the real incident:
    assert "cohort-001" in ids       # "millennial"
    assert "cohort-002" in ids       # "perfectionist"
    assert "therapeutic-002" in ids  # "underselling"
    assert "cohort-003" in ids       # "operator, builder, not a commissioner"


def test_classifier_catches_paraphrase(capsys, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    real_init = LLMClassifier.__init__

    def wrapped_init(self, provider, cache, stats=None, verbose=False, stderr=None):
        real_init(self, StubProvider(), cache, stats=stats, verbose=verbose, stderr=stderr)

    with patch.object(LLMClassifier, "__init__", wrapped_init):
        with patch("memory_audit.cli._select_provider",
                   return_value=(StubProvider(), None)):
            code = cli.main([str(FIXTURES), "--json"])

    assert code == 1
    data = json.loads(capsys.readouterr().out)
    paraphrase_findings = [f for f in data["findings"]
                           if f["rule_id"] == "llm-paraphrase"]
    assert len(paraphrase_findings) >= 1
    assert any("avoids bold claims" in f["excerpt"]
               for f in paraphrase_findings)


def test_exit_code_one_on_findings(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = cli.main([str(FIXTURES), "--regex-only"])
    assert code == 1
