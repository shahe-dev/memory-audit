from pathlib import Path

from memory_audit.cache import ClassifierCache
from memory_audit.detectors.llm_classifier import LLMClassifier
from memory_audit.models import Finding, MemoryFile, Paragraph


class FakeProvider:
    name = "fake"
    model = "fake-model-v1"

    def __init__(self, answers):
        self.answers = answers
        self.calls = 0

    def classify(self, prompt):
        self.calls += 1
        for key, value in self.answers.items():
            if key in prompt:
                return value
        return {"classification": "observation", "reason": "default"}


def mf_with(text, frontmatter=None):
    return MemoryFile(
        path=Path("x.md"),
        relative_path="x.md",
        frontmatter=frontmatter or {},
        paragraphs=[Paragraph(text=text, start_line=1, end_line=1)],
    )


def test_flags_compression_classification(tmp_path):
    provider = FakeProvider({"avoids bold claims":
        {"classification": "compression", "reason": "Behavioral attribution"}})
    cache = ClassifierCache(tmp_path)
    det = LLMClassifier(provider, cache)
    findings = det.scan([mf_with("user consistently avoids bold claims about work")])
    assert len(findings) == 1
    assert findings[0].rule_id == "llm-paraphrase"
    assert findings[0].category == "paraphrase"
    assert findings[0].source_detector == "llm-classifier"
    assert "Behavioral attribution" in findings[0].rationale


def test_does_not_flag_observation(tmp_path):
    provider = FakeProvider({"CV has 4":
        {"classification": "observation", "reason": "factual"}})
    det = LLMClassifier(provider, ClassifierCache(tmp_path))
    findings = det.scan([mf_with("CV has 4 of 16 systems")])
    assert findings == []


def test_does_not_flag_user_stated(tmp_path):
    provider = FakeProvider({"I am":
        {"classification": "user-stated", "reason": "user said so"}})
    det = LLMClassifier(provider, ClassifierCache(tmp_path))
    findings = det.scan([mf_with("I am careful about my portfolio claims")])
    assert findings == []


def test_skips_paragraph_with_regex_hit(tmp_path):
    provider = FakeProvider({})
    det = LLMClassifier(provider, ClassifierCache(tmp_path))
    regex_finding = Finding(
        file="x.md", line=1, category="cohort", rule_id="cohort-001",
        severity="high", excerpt="millennial", rationale="...",
        source_detector="regex",
    )
    det.scan([mf_with("millennial perfectionist")],
             prior_findings=[regex_finding])
    assert provider.calls == 0


def test_skips_user_stated_frontmatter(tmp_path):
    provider = FakeProvider({})
    det = LLMClassifier(provider, ClassifierCache(tmp_path))
    det.scan([mf_with("anything", frontmatter={"user_stated": True})])
    assert provider.calls == 0


def test_skips_user_stated_tag(tmp_path):
    provider = FakeProvider({})
    det = LLMClassifier(provider, ClassifierCache(tmp_path))
    det.scan([mf_with("[USER-STATED] I consistently avoid bold claims")])
    assert provider.calls == 0


def test_cache_hit_skips_provider(tmp_path):
    provider = FakeProvider({"text":
        {"classification": "compression", "reason": "x"}})
    cache = ClassifierCache(tmp_path)
    det = LLMClassifier(provider, cache)
    det.scan([mf_with("text paragraph")])
    first_calls = provider.calls
    det2 = LLMClassifier(provider, cache)
    det2.scan([mf_with("text paragraph")])
    assert provider.calls == first_calls


def test_stats_records_paragraphs_classified(tmp_path):
    from memory_audit.models import ScanStats
    provider = FakeProvider({})
    stats = ScanStats()
    det = LLMClassifier(provider, ClassifierCache(tmp_path), stats=stats)
    det.scan([mf_with("some text here")])
    assert stats.paragraphs_classified == 1


def test_verbose_prints_to_stderr(tmp_path):
    import io
    provider = FakeProvider({"text": {"classification": "observation", "reason": "factual"}})
    stderr = io.StringIO()
    det = LLMClassifier(provider, ClassifierCache(tmp_path), verbose=True, stderr=stderr)
    det.scan([mf_with("some text here")])
    out = stderr.getvalue()
    assert "[verbose] classify:" in out
    assert "[verbose] verdict: observation" in out
