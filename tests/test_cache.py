from memory_audit.cache import ClassifierCache


def test_miss_returns_none(tmp_path):
    c = ClassifierCache(tmp_path)
    assert c.get("some text", "v1", "model-x") is None


def test_hit_returns_cached(tmp_path):
    c = ClassifierCache(tmp_path)
    c.set("text", "v1", "model-x",
          {"classification": "observation", "reason": "factual"})
    got = c.get("text", "v1", "model-x")
    assert got == {"classification": "observation", "reason": "factual"}


def test_different_prompt_version_is_different_key(tmp_path):
    c = ClassifierCache(tmp_path)
    c.set("text", "v1", "model-x", {"classification": "compression", "reason": "x"})
    assert c.get("text", "v2", "model-x") is None


def test_different_model_is_different_key(tmp_path):
    c = ClassifierCache(tmp_path)
    c.set("text", "v1", "model-x", {"classification": "compression", "reason": "x"})
    assert c.get("text", "v1", "model-y") is None


def test_disabled_cache_always_misses(tmp_path):
    c = ClassifierCache(tmp_path, enabled=False)
    c.set("text", "v1", "model-x", {"classification": "compression", "reason": "x"})
    assert c.get("text", "v1", "model-x") is None
