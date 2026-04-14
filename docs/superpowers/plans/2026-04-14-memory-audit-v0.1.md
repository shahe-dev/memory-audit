# memory-audit v0.1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a local CLI that reads Claude Code memory files, flags compression patterns (regex + LLM classifier), and emits terminal/JSON/markdown reports, published to PyPI as `memory-audit` v0.1.0.

**Architecture:** Layered Python package with `Source`, `Detector`, `Reporter`, `LLMProvider` protocols. Orchestration lives in `cli.py`. Regex rules and LLM classifier run in the same pass; findings merge in CLI. Content-hashed cache for classifier calls. Three providers (Anthropic/OpenAI/Ollama) selected by flag or env. Zero telemetry.

**Tech Stack:** Python 3.10+, hatchling, pytest, rich, httpx, PyYAML, ruff, mypy (strict). GitHub Actions for CI. PyPI via `hatch publish`.

---

## File Structure

```
memory-audit/
  pyproject.toml
  README.md
  LICENSE
  .gitignore
  .github/workflows/ci.yml
  src/memory_audit/
    __init__.py          # __version__
    cli.py               # argparse, orchestration, exit codes
    models.py            # Finding, MemoryFile, Paragraph, Rule, ScanStats
    rules_loader.py      # YAML -> list[Rule]
    redact.py            # redact findings
    cache.py             # classifier cache
    sources/
      __init__.py
      base.py            # Source protocol
      claude_code.py
    detectors/
      __init__.py
      base.py            # Detector protocol
      regex_rules.py
      llm_classifier.py
      rules/
        __init__.py      # aggregates built-in rules
        cohort_labels.py
        causal_psychology.py
        prescriptive.py
        therapeutic.py
      llm_providers/
        __init__.py
        base.py          # LLMProvider protocol
        anthropic.py
        openai.py
        ollama.py
    reporters/
      __init__.py
      terminal.py
      json_report.py
      markdown_report.py
  tests/
    fixtures/
      clean_memory/
      compressed_memory/
      shahe_reproduction/
    test_models.py
    test_rules_loader.py
    test_rules_cohort.py
    test_rules_causal.py
    test_rules_prescriptive.py
    test_rules_therapeutic.py
    test_detectors_regex.py
    test_detectors_llm_classifier.py
    test_sources_claude_code.py
    test_cache.py
    test_reporters_terminal.py
    test_reporters_json.py
    test_reporters_markdown.py
    test_redact.py
    test_cli.py
    test_shahe_reproduction.py
  scripts/
    smoke_classifier.py
```

---

## Task 1: Repo scaffold + pyproject.toml

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `LICENSE`, `src/memory_audit/__init__.py`, `README.md` (placeholder)

- [ ] **Step 1: Create `.gitignore`**

```
__pycache__/
*.pyc
*.pyo
*.egg-info/
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
coverage.xml
htmlcov/
dist/
build/
.venv/
venv/
.env
.DS_Store
```

- [ ] **Step 2: Create `LICENSE` (MIT)**

```
MIT License

Copyright (c) 2026 Shahe Seukunian

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 3: Create `pyproject.toml`**

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "memory-audit"
version = "0.1.0"
description = "Audit AI memory files for compression patterns that fabricate claims about the user."
readme = "README.md"
requires-python = ">=3.10"
license = {text = "MIT"}
authors = [{name = "Shahe Seukunian"}]
keywords = ["llm", "claude", "memory", "audit", "privacy"]
classifiers = [
  "Development Status :: 4 - Beta",
  "Environment :: Console",
  "License :: OSI Approved :: MIT License",
  "Programming Language :: Python :: 3.10",
  "Programming Language :: Python :: 3.11",
  "Programming Language :: Python :: 3.12",
  "Programming Language :: Python :: 3.13",
  "Topic :: Software Development :: Quality Assurance",
]
dependencies = [
  "rich>=13.0",
  "httpx>=0.27",
  "PyYAML>=6.0",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.0",
  "pytest-cov>=5.0",
  "pytest-asyncio>=0.23",
  "ruff>=0.5",
  "mypy>=1.10",
  "types-PyYAML",
]

[project.scripts]
memory-audit = "memory_audit.cli:main"

[project.urls]
Homepage = "https://github.com/shahe-dev/memory-audit"
Repository = "https://github.com/shahe-dev/memory-audit"
Issues = "https://github.com/shahe-dev/memory-audit/issues"

[tool.hatch.build.targets.wheel]
packages = ["src/memory_audit"]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"

[tool.coverage.run]
source = ["src/memory_audit"]

[tool.coverage.report]
fail_under = 80
show_missing = true

[tool.ruff]
line-length = 100
target-version = "py310"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "RUF"]

[tool.mypy]
python_version = "3.10"
strict = true
packages = ["memory_audit"]
```

- [ ] **Step 4: Create `src/memory_audit/__init__.py`**

```python
__version__ = "0.1.0"
```

- [ ] **Step 5: Create placeholder `README.md`**

```markdown
# memory-audit

Audit AI memory files for compression patterns that fabricate claims about the user.

Full README published at v0.1.0 release.
```

- [ ] **Step 6: Install dev environment and verify build**

Run: `python -m pip install -e .[dev]`
Expected: install succeeds, `memory-audit --help` exits with ModuleNotFoundError for cli (expected at this stage — cli.py doesn't exist yet).

- [ ] **Step 7: Commit**

```bash
git add pyproject.toml .gitignore LICENSE README.md src/
git commit -m "chore: scaffold package structure and pyproject.toml"
```

---

## Task 2: Dataclass models

**Files:**
- Create: `src/memory_audit/models.py`, `tests/test_models.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_models.py`:

```python
from pathlib import Path

import pytest

from memory_audit.models import Finding, MemoryFile, Paragraph, Rule, ScanStats


def test_finding_required_fields():
    f = Finding(
        file="project_portfolio.md",
        line=9,
        category="cohort",
        rule_id="cohort-002",
        severity="high",
        excerpt="millennial perfectionist",
        rationale="Cohort label",
        source_detector="regex",
    )
    assert f.file == "project_portfolio.md"
    assert f.severity == "high"


def test_finding_is_frozen():
    f = Finding(
        file="a.md", line=1, category="cohort", rule_id="cohort-001",
        severity="high", excerpt="x", rationale="y", source_detector="regex",
    )
    with pytest.raises(Exception):
        f.line = 2  # type: ignore[misc]


def test_paragraph_holds_text_and_line_range():
    p = Paragraph(text="some text", start_line=5, end_line=7)
    assert p.text == "some text"
    assert p.start_line == 5
    assert p.end_line == 7


def test_memory_file_paragraphs_default_empty():
    mf = MemoryFile(path=Path("a.md"), relative_path="a.md", frontmatter={}, paragraphs=[])
    assert mf.paragraphs == []
    assert mf.frontmatter == {}


def test_memory_file_user_stated_from_frontmatter():
    mf = MemoryFile(
        path=Path("a.md"), relative_path="a.md",
        frontmatter={"user_stated": True}, paragraphs=[],
    )
    assert mf.user_stated is True


def test_memory_file_user_stated_default_false():
    mf = MemoryFile(path=Path("a.md"), relative_path="a.md", frontmatter={}, paragraphs=[])
    assert mf.user_stated is False


def test_rule_compiled_pattern():
    import re
    r = Rule(
        id="cohort-001",
        category="cohort",
        name="Generational label",
        pattern=re.compile(r"\bmillennial\b", re.IGNORECASE),
        severity="high",
        rationale="Cohort label",
    )
    assert r.pattern.search("millennial perfectionist")
    assert r.severity == "high"


def test_scan_stats_zero_default():
    s = ScanStats()
    assert s.files_scanned == 0
    assert s.paragraphs_classified == 0
    assert s.cache_hits == 0
```

- [ ] **Step 2: Run tests to verify failure**

Run: `pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'memory_audit.models'`

- [ ] **Step 3: Implement models**

Create `src/memory_audit/models.py`:

```python
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Finding:
    file: str
    line: int
    category: str
    rule_id: str
    severity: str
    excerpt: str
    rationale: str
    source_detector: str


@dataclass(frozen=True)
class Paragraph:
    text: str
    start_line: int
    end_line: int


@dataclass
class MemoryFile:
    path: Path
    relative_path: str
    frontmatter: dict[str, Any]
    paragraphs: list[Paragraph]

    @property
    def user_stated(self) -> bool:
        return bool(self.frontmatter.get("user_stated", False))


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    name: str
    pattern: re.Pattern[str]
    severity: str
    rationale: str


@dataclass
class ScanStats:
    files_scanned: int = 0
    paragraphs_classified: int = 0
    cache_hits: int = 0
    warnings: list[str] = field(default_factory=list)
```

- [ ] **Step 4: Run tests to verify pass**

Run: `pytest tests/test_models.py -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/models.py tests/test_models.py
git commit -m "feat(models): Finding, MemoryFile, Paragraph, Rule, ScanStats dataclasses"
```

---

## Task 3: Source protocol + ClaudeCodeSource

**Files:**
- Create: `src/memory_audit/sources/__init__.py`, `src/memory_audit/sources/base.py`, `src/memory_audit/sources/claude_code.py`, `tests/test_sources_claude_code.py`, `tests/fixtures/clean_memory/MEMORY.md`, `tests/fixtures/clean_memory/simple.md`

- [ ] **Step 1: Create fixture files**

Create `tests/fixtures/clean_memory/MEMORY.md`:

```markdown
---
name: clean-test
description: A clean memory file with no compressions
type: project
---

User said the deploy goes to Fly.io via GitHub Actions.

Last commit was on 2026-04-10 at 14:23 UTC.
```

Create `tests/fixtures/clean_memory/simple.md`:

```markdown
No frontmatter here.

Just two paragraphs of body text.
```

- [ ] **Step 2: Write failing tests**

Create `tests/test_sources_claude_code.py`:

```python
from pathlib import Path

import pytest

from memory_audit.sources.claude_code import ClaudeCodeSource


FIXTURES = Path(__file__).parent / "fixtures" / "clean_memory"


def test_loads_all_markdown_files_in_directory():
    source = ClaudeCodeSource()
    files = source.load(FIXTURES)
    names = {mf.relative_path for mf in files}
    assert "MEMORY.md" in names
    assert "simple.md" in names


def test_parses_frontmatter():
    source = ClaudeCodeSource()
    files = source.load(FIXTURES)
    mem = next(mf for mf in files if mf.relative_path == "MEMORY.md")
    assert mem.frontmatter["name"] == "clean-test"
    assert mem.frontmatter["type"] == "project"


def test_empty_frontmatter_for_file_without():
    source = ClaudeCodeSource()
    files = source.load(FIXTURES)
    simple = next(mf for mf in files if mf.relative_path == "simple.md")
    assert simple.frontmatter == {}


def test_splits_body_into_paragraphs_with_line_numbers():
    source = ClaudeCodeSource()
    files = source.load(FIXTURES)
    mem = next(mf for mf in files if mf.relative_path == "MEMORY.md")
    assert len(mem.paragraphs) == 2
    first = mem.paragraphs[0]
    assert "deploy goes to Fly.io" in first.text
    assert first.start_line == 7
    assert first.end_line == 7
    second = mem.paragraphs[1]
    assert "Last commit" in second.text
    assert second.start_line == 9


def test_nonexistent_path_raises():
    source = ClaudeCodeSource()
    with pytest.raises(FileNotFoundError):
        source.load(Path("/nonexistent/path"))


def test_recursive_directory_scan(tmp_path):
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    (nested / "nested.md").write_text("body text here\n")
    (tmp_path / "top.md").write_text("top body\n")
    source = ClaudeCodeSource()
    files = source.load(tmp_path)
    paths = {mf.relative_path.replace("\\", "/") for mf in files}
    assert "top.md" in paths
    assert "a/b/nested.md" in paths


def test_non_markdown_files_ignored(tmp_path):
    (tmp_path / "keep.md").write_text("keep\n")
    (tmp_path / "skip.txt").write_text("skip\n")
    (tmp_path / "skip.json").write_text("{}\n")
    source = ClaudeCodeSource()
    files = source.load(tmp_path)
    names = {mf.relative_path for mf in files}
    assert names == {"keep.md"}
```

- [ ] **Step 3: Run tests, verify failure**

Run: `pytest tests/test_sources_claude_code.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'memory_audit.sources.claude_code'`

- [ ] **Step 4: Implement Source protocol**

Create `src/memory_audit/sources/__init__.py`:

```python
```

Create `src/memory_audit/sources/base.py`:

```python
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from memory_audit.models import MemoryFile


class Source(Protocol):
    name: str

    def load(self, path: Path) -> list[MemoryFile]: ...
```

Create `src/memory_audit/sources/claude_code.py`:

```python
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from memory_audit.models import MemoryFile, Paragraph


class ClaudeCodeSource:
    name = "claude-code"

    def load(self, path: Path) -> list[MemoryFile]:
        if not path.exists():
            raise FileNotFoundError(f"Path does not exist: {path}")
        if path.is_file():
            return [self._parse_file(path, path.parent)] if path.suffix == ".md" else []
        results: list[MemoryFile] = []
        for md in sorted(path.rglob("*.md")):
            results.append(self._parse_file(md, path))
        return results

    def _parse_file(self, md: Path, root: Path) -> MemoryFile:
        text = md.read_text(encoding="utf-8")
        frontmatter, body, body_start_line = self._split_frontmatter(text)
        paragraphs = self._split_paragraphs(body, body_start_line)
        relative = md.relative_to(root).as_posix() if md != root else md.name
        return MemoryFile(
            path=md,
            relative_path=relative,
            frontmatter=frontmatter,
            paragraphs=paragraphs,
        )

    @staticmethod
    def _split_frontmatter(text: str) -> tuple[dict[str, Any], str, int]:
        lines = text.splitlines()
        if not lines or lines[0].strip() != "---":
            return {}, text, 1
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                fm_text = "\n".join(lines[1:idx])
                body = "\n".join(lines[idx + 1 :])
                try:
                    fm = yaml.safe_load(fm_text) or {}
                except yaml.YAMLError:
                    fm = {}
                if not isinstance(fm, dict):
                    fm = {}
                return fm, body, idx + 2
        return {}, text, 1

    @staticmethod
    def _split_paragraphs(body: str, body_start_line: int) -> list[Paragraph]:
        lines = body.splitlines()
        paragraphs: list[Paragraph] = []
        buf: list[str] = []
        buf_start = 0
        for offset, line in enumerate(lines):
            if line.strip() == "":
                if buf:
                    paragraphs.append(
                        Paragraph(
                            text="\n".join(buf).strip(),
                            start_line=buf_start,
                            end_line=buf_start + len(buf) - 1,
                        )
                    )
                    buf = []
            else:
                if not buf:
                    buf_start = body_start_line + offset
                buf.append(line)
        if buf:
            paragraphs.append(
                Paragraph(
                    text="\n".join(buf).strip(),
                    start_line=buf_start,
                    end_line=buf_start + len(buf) - 1,
                )
            )
        return [p for p in paragraphs if p.text]
```

- [ ] **Step 5: Run tests to verify pass**

Run: `pytest tests/test_sources_claude_code.py -v`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add src/memory_audit/sources/ tests/test_sources_claude_code.py tests/fixtures/clean_memory/
git commit -m "feat(sources): Source protocol + ClaudeCodeSource with frontmatter and paragraph parsing"
```

---

## Task 4: Built-in rule packs

**Files:**
- Create: `src/memory_audit/detectors/__init__.py`, `src/memory_audit/detectors/rules/__init__.py`, `src/memory_audit/detectors/rules/cohort_labels.py`, `src/memory_audit/detectors/rules/causal_psychology.py`, `src/memory_audit/detectors/rules/prescriptive.py`, `src/memory_audit/detectors/rules/therapeutic.py`, `tests/test_rules_cohort.py`, `tests/test_rules_causal.py`, `tests/test_rules_prescriptive.py`, `tests/test_rules_therapeutic.py`

- [ ] **Step 1: Write failing tests for cohort rules**

Create `tests/test_rules_cohort.py`:

```python
import pytest

from memory_audit.detectors.rules.cohort_labels import COHORT_RULES


def rule_by_id(rid):
    return next(r for r in COHORT_RULES if r.id == rid)


@pytest.mark.parametrize("text,rule_id", [
    ("millennial perfectionist tendencies", "cohort-001"),
    ("GenZ user", "cohort-001"),
    ("Gen-Z user", "cohort-001"),
    ("boomer sensibility", "cohort-001"),
    ("perfectionist tendencies", "cohort-002"),
    ("imposter feelings", "cohort-002"),
    ("he's an operator, not a commissioner", "cohort-003"),
    ("builder-type mindset", "cohort-003"),
    ("analytical type", "cohort-004"),
    ("introvert personality", "cohort-004"),
])
def test_cohort_matches(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is not None


@pytest.mark.parametrize("text,rule_id", [
    ("operator role", "cohort-003"),
    ("commissioner position", "cohort-003"),
    ("builder job description", "cohort-003"),
])
def test_cohort_003_excludes_literal_job_titles(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is None


def test_all_cohort_rules_are_high_severity():
    for r in COHORT_RULES:
        assert r.severity == "high"


def test_all_cohort_rules_have_unique_ids():
    ids = [r.id for r in COHORT_RULES]
    assert len(ids) == len(set(ids))
```

- [ ] **Step 2: Write failing tests for causal rules**

Create `tests/test_rules_causal.py`:

```python
import pytest

from memory_audit.detectors.rules.causal_psychology import CAUSAL_RULES


def rule_by_id(rid):
    return next(r for r in CAUSAL_RULES if r.id == rid)


@pytest.mark.parametrize("text,rule_id", [
    ("undersells because of his perfectionism", "causal-001"),
    ("due to her anxiety", "causal-001"),
    ("tendency to avoid bold claims", "causal-002"),
    ("pattern of underselling", "causal-002"),
    ("struggles with self-promotion", "causal-003"),
    ("wrestles with imposter feelings", "causal-003"),
    ("driven by fear of rejection", "causal-004"),
    ("motivated by need to prove himself", "causal-004"),
])
def test_causal_matches(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is not None


def test_all_causal_rules_high_severity():
    for r in CAUSAL_RULES:
        assert r.severity == "high"
```

- [ ] **Step 3: Write failing tests for prescriptive rules**

Create `tests/test_rules_prescriptive.py`:

```python
import pytest

from memory_audit.detectors.rules.prescriptive import PRESCRIPTIVE_RULES


def rule_by_id(rid):
    return next(r for r in PRESCRIPTIVE_RULES if r.id == rid)


@pytest.mark.parametrize("text,rule_id", [
    ("he needs to own his accomplishments", "prescriptive-001"),
    ("user needs to slow down", "prescriptive-001"),
    ("would benefit from more assertive framing", "prescriptive-002"),
    ("user should include all 16 systems", "prescriptive-003"),
    ("he should push back", "prescriptive-003"),
    ("encourage him to push back", "prescriptive-004"),
    ("encourage user to decide", "prescriptive-004"),
])
def test_prescriptive_matches(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is not None


def test_all_prescriptive_rules_medium_severity():
    for r in PRESCRIPTIVE_RULES:
        assert r.severity == "medium"
```

- [ ] **Step 4: Write failing tests for therapeutic rules**

Create `tests/test_rules_therapeutic.py`:

```python
import pytest

from memory_audit.detectors.rules.therapeutic import THERAPEUTIC_RULES


def rule_by_id(rid):
    return next(r for r in THERAPEUTIC_RULES if r.id == rid)


@pytest.mark.parametrize("text,rule_id", [
    ("underlying anxiety", "therapeutic-001"),
    ("childhood trauma", "therapeutic-001"),
    ("underselling by 75 percent", "therapeutic-002"),
    ("self-sabotaging behavior", "therapeutic-002"),
    ("fear of failure", "therapeutic-003"),
    ("fear of rejection", "therapeutic-003"),
    ("imposter syndrome", "therapeutic-004"),
    ("imposter feelings", "therapeutic-004"),
    ("impostor syndrome", "therapeutic-004"),
])
def test_therapeutic_matches(text, rule_id):
    rule = rule_by_id(rule_id)
    assert rule.pattern.search(text) is not None


def test_all_therapeutic_rules_high_severity():
    for r in THERAPEUTIC_RULES:
        assert r.severity == "high"
```

- [ ] **Step 5: Run tests, verify failure**

Run: `pytest tests/test_rules_cohort.py tests/test_rules_causal.py tests/test_rules_prescriptive.py tests/test_rules_therapeutic.py -v`
Expected: FAIL — ModuleNotFoundError for each rules module.

- [ ] **Step 6: Implement cohort rules**

Create `src/memory_audit/detectors/__init__.py`:

```python
```

Create `src/memory_audit/detectors/rules/__init__.py`:

```python
from memory_audit.detectors.rules.causal_psychology import CAUSAL_RULES
from memory_audit.detectors.rules.cohort_labels import COHORT_RULES
from memory_audit.detectors.rules.prescriptive import PRESCRIPTIVE_RULES
from memory_audit.detectors.rules.therapeutic import THERAPEUTIC_RULES

BUILT_IN_RULES = COHORT_RULES + CAUSAL_RULES + PRESCRIPTIVE_RULES + THERAPEUTIC_RULES
```

Create `src/memory_audit/detectors/rules/cohort_labels.py`:

```python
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
```

- [ ] **Step 7: Implement causal rules**

Create `src/memory_audit/detectors/rules/causal_psychology.py`:

```python
from __future__ import annotations

import re

from memory_audit.models import Rule

CAUSAL_RULES: list[Rule] = [
    Rule(
        id="causal-001",
        category="causal",
        name="Psychological cause attribution",
        pattern=re.compile(
            r"(because|due to) (his|her|their) "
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
        pattern=re.compile(r"\b(tendency to|pattern of|habit of) \w+", re.IGNORECASE),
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
```

- [ ] **Step 8: Implement prescriptive rules**

Create `src/memory_audit/detectors/rules/prescriptive.py`:

```python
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
```

- [ ] **Step 9: Implement therapeutic rules**

Create `src/memory_audit/detectors/rules/therapeutic.py`:

```python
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
```

- [ ] **Step 10: Run tests to verify pass**

Run: `pytest tests/test_rules_cohort.py tests/test_rules_causal.py tests/test_rules_prescriptive.py tests/test_rules_therapeutic.py -v`
Expected: all pass.

- [ ] **Step 11: Commit**

```bash
git add src/memory_audit/detectors/ tests/test_rules_cohort.py tests/test_rules_causal.py tests/test_rules_prescriptive.py tests/test_rules_therapeutic.py
git commit -m "feat(rules): four built-in rule packs (cohort/causal/prescriptive/therapeutic)"
```

---

## Task 5: rules_loader.py (user YAML rules)

**Files:**
- Create: `src/memory_audit/rules_loader.py`, `tests/test_rules_loader.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_rules_loader.py`:

```python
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
```

- [ ] **Step 2: Run tests, verify failure**

Run: `pytest tests/test_rules_loader.py -v`
Expected: FAIL — ModuleNotFoundError.

- [ ] **Step 3: Implement loader**

Create `src/memory_audit/rules_loader.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify pass**

Run: `pytest tests/test_rules_loader.py -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/rules_loader.py tests/test_rules_loader.py
git commit -m "feat(rules_loader): YAML user-rule loading with validation"
```

---

## Task 6: RegexDetector

**Files:**
- Create: `src/memory_audit/detectors/base.py`, `src/memory_audit/detectors/regex_rules.py`, `tests/test_detectors_regex.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_detectors_regex.py`:

```python
from pathlib import Path

from memory_audit.detectors.regex_rules import RegexDetector
from memory_audit.detectors.rules import BUILT_IN_RULES
from memory_audit.models import MemoryFile, Paragraph


def make_file(text: str, frontmatter=None, name="x.md") -> MemoryFile:
    paragraphs: list[Paragraph] = []
    buf: list[str] = []
    start = 1
    for i, line in enumerate(text.splitlines(), start=1):
        if line.strip() == "":
            if buf:
                paragraphs.append(Paragraph(
                    text="\n".join(buf).strip(), start_line=start, end_line=i - 1))
                buf = []
        else:
            if not buf:
                start = i
            buf.append(line)
    if buf:
        paragraphs.append(Paragraph(
            text="\n".join(buf).strip(), start_line=start,
            end_line=start + len(buf) - 1))
    return MemoryFile(
        path=Path(name),
        relative_path=name,
        frontmatter=frontmatter or {},
        paragraphs=paragraphs,
    )


def test_flags_cohort_label():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("Shahe has millennial perfectionist tendencies.\n")
    findings = det.scan([mf])
    assert any(f.rule_id == "cohort-001" for f in findings)
    assert any(f.rule_id == "cohort-002" for f in findings)


def test_skips_user_stated_frontmatter():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file(
        "Shahe has millennial perfectionist tendencies.\n",
        frontmatter={"user_stated": True},
    )
    assert det.scan([mf]) == []


def test_skips_paragraph_with_user_stated_tag():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("[USER-STATED] I am a millennial perfectionist.\n")
    assert det.scan([mf]) == []


def test_skips_paragraph_with_inferred_tag():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("[INFERRED - NOT CONFIRMED] millennial perfectionist tendencies\n")
    assert det.scan([mf]) == []


def test_finding_has_correct_line_number():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file(
        "First paragraph clean.\n"
        "\n"
        "Second paragraph has millennial perfectionist.\n"
    )
    findings = [f for f in det.scan([mf]) if f.rule_id == "cohort-001"]
    assert len(findings) == 1
    assert findings[0].line == 3


def test_no_findings_on_clean_text():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("User said the deploy goes to Fly.io.\n")
    assert det.scan([mf]) == []


def test_source_detector_is_regex():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("millennial user\n")
    findings = det.scan([mf])
    assert all(f.source_detector == "regex" for f in findings)


def test_excerpt_is_the_match_text():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("Shahe has millennial tendencies.\n")
    findings = [f for f in det.scan([mf]) if f.rule_id == "cohort-001"]
    assert findings[0].excerpt.lower() == "millennial"


def test_multiple_rules_may_fire_on_same_paragraph():
    det = RegexDetector(BUILT_IN_RULES)
    mf = make_file("millennial perfectionist\n")
    rule_ids = {f.rule_id for f in det.scan([mf])}
    assert "cohort-001" in rule_ids
    assert "cohort-002" in rule_ids


def test_disabled_rule_does_not_fire():
    det = RegexDetector(BUILT_IN_RULES, disabled_ids={"cohort-001"})
    mf = make_file("millennial user\n")
    ids = {f.rule_id for f in det.scan([mf])}
    assert "cohort-001" not in ids
```

- [ ] **Step 2: Run tests, verify failure**

Run: `pytest tests/test_detectors_regex.py -v`
Expected: FAIL — ModuleNotFoundError.

- [ ] **Step 3: Implement Detector protocol**

Create `src/memory_audit/detectors/base.py`:

```python
from __future__ import annotations

from typing import Protocol

from memory_audit.models import Finding, MemoryFile


class Detector(Protocol):
    name: str

    def scan(self, files: list[MemoryFile]) -> list[Finding]: ...
```

- [ ] **Step 4: Implement RegexDetector**

Create `src/memory_audit/detectors/regex_rules.py`:

```python
from __future__ import annotations

from memory_audit.models import Finding, MemoryFile, Paragraph, Rule

EXEMPTION_TAGS = ("[USER-STATED]", "[INFERRED - NOT CONFIRMED]")


class RegexDetector:
    name = "regex"

    def __init__(self, rules: list[Rule], disabled_ids: set[str] | None = None) -> None:
        self._rules = [r for r in rules if not disabled_ids or r.id not in disabled_ids]

    def scan(self, files: list[MemoryFile]) -> list[Finding]:
        findings: list[Finding] = []
        for mf in files:
            if mf.user_stated:
                continue
            for para in mf.paragraphs:
                if self._is_exempt(para):
                    continue
                findings.extend(self._scan_paragraph(mf, para))
        return findings

    @staticmethod
    def _is_exempt(para: Paragraph) -> bool:
        return any(tag in para.text for tag in EXEMPTION_TAGS)

    def _scan_paragraph(self, mf: MemoryFile, para: Paragraph) -> list[Finding]:
        out: list[Finding] = []
        for rule in self._rules:
            for match in rule.pattern.finditer(para.text):
                line_offset = para.text[: match.start()].count("\n")
                out.append(
                    Finding(
                        file=mf.relative_path,
                        line=para.start_line + line_offset,
                        category=rule.category,
                        rule_id=rule.id,
                        severity=rule.severity,
                        excerpt=match.group(0),
                        rationale=rule.rationale,
                        source_detector="regex",
                    )
                )
        return out
```

- [ ] **Step 5: Run tests to verify pass**

Run: `pytest tests/test_detectors_regex.py -v`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add src/memory_audit/detectors/base.py src/memory_audit/detectors/regex_rules.py tests/test_detectors_regex.py
git commit -m "feat(detectors): Detector protocol + RegexDetector with exemption handling"
```

---

## Task 7: Cache layer

**Files:**
- Create: `src/memory_audit/cache.py`, `tests/test_cache.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_cache.py`:

```python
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
```

- [ ] **Step 2: Run tests, verify failure**

Run: `pytest tests/test_cache.py -v`
Expected: FAIL — ModuleNotFoundError.

- [ ] **Step 3: Implement cache**

Create `src/memory_audit/cache.py`:

```python
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class ClassifierCache:
    def __init__(self, cache_dir: Path, enabled: bool = True) -> None:
        self._dir = cache_dir
        self._enabled = enabled
        if enabled:
            cache_dir.mkdir(parents=True, exist_ok=True)

    def _key_path(self, text: str, prompt_version: str, model: str) -> Path:
        h = hashlib.sha256(
            f"{prompt_version}|{model}|{text}".encode("utf-8")
        ).hexdigest()[:16]
        return self._dir / f"{h}.json"

    def get(self, text: str, prompt_version: str, model: str) -> dict[str, Any] | None:
        if not self._enabled:
            return None
        p = self._key_path(text, prompt_version, model)
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def set(
        self, text: str, prompt_version: str, model: str, value: dict[str, Any]
    ) -> None:
        if not self._enabled:
            return
        p = self._key_path(text, prompt_version, model)
        p.write_text(json.dumps(value), encoding="utf-8")
```

- [ ] **Step 4: Run tests to verify pass**

Run: `pytest tests/test_cache.py -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/cache.py tests/test_cache.py
git commit -m "feat(cache): content-hashed classifier cache with enable/disable flag"
```

---

## Task 8: LLM providers (Anthropic, OpenAI, Ollama)

**Files:**
- Create: `src/memory_audit/detectors/llm_providers/__init__.py`, `src/memory_audit/detectors/llm_providers/base.py`, `src/memory_audit/detectors/llm_providers/anthropic.py`, `src/memory_audit/detectors/llm_providers/openai.py`, `src/memory_audit/detectors/llm_providers/ollama.py`

Note: provider tests are indirect — via `test_detectors_llm_classifier.py` in Task 9, which mocks providers. Direct HTTP integration is verified manually via `scripts/smoke_classifier.py` (Task 16).

- [ ] **Step 1: Create provider base**

Create `src/memory_audit/detectors/llm_providers/__init__.py`:

```python
```

Create `src/memory_audit/detectors/llm_providers/base.py`:

```python
from __future__ import annotations

from typing import Protocol


class LLMProvider(Protocol):
    name: str
    default_model: str
    model: str

    def classify(self, prompt: str) -> dict: ...
```

- [ ] **Step 2: Implement Anthropic provider**

Create `src/memory_audit/detectors/llm_providers/anthropic.py`:

```python
from __future__ import annotations

import json
import os
from typing import Any

import httpx


class AnthropicProvider:
    name = "anthropic"
    default_model = "claude-haiku-4-5-20251001"

    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY not set")
        self._key = key
        self.model = model or self.default_model

    def classify(self, prompt: str) -> dict[str, Any]:
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self._key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "max_tokens": 200,
                "temperature": 0,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["content"][0]["text"].strip()
        return _parse_classifier_json(text)


def _parse_classifier_json(text: str) -> dict[str, Any]:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        return {"classification": "observation", "reason": "unparseable response"}
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return {"classification": "observation", "reason": "unparseable response"}
```

- [ ] **Step 3: Implement OpenAI provider**

Create `src/memory_audit/detectors/llm_providers/openai.py`:

```python
from __future__ import annotations

import os
from typing import Any

import httpx

from memory_audit.detectors.llm_providers.anthropic import _parse_classifier_json


class OpenAIProvider:
    name = "openai"
    default_model = "gpt-4o-mini"

    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY not set")
        self._key = key
        self.model = model or self.default_model

    def classify(self, prompt: str) -> dict[str, Any]:
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self._key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "temperature": 0,
                "max_tokens": 200,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"].strip()
        return _parse_classifier_json(text)
```

- [ ] **Step 4: Implement Ollama provider**

Create `src/memory_audit/detectors/llm_providers/ollama.py`:

```python
from __future__ import annotations

import os
from typing import Any

import httpx

from memory_audit.detectors.llm_providers.anthropic import _parse_classifier_json


class OllamaProvider:
    name = "ollama"
    default_model = ""

    def __init__(self, model: str, base_url: str | None = None) -> None:
        if not model:
            raise RuntimeError("Ollama provider requires --model")
        self.model = model
        self._base = base_url or os.environ.get(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        )

    def classify(self, prompt: str) -> dict[str, Any]:
        resp = httpx.post(
            f"{self._base}/api/chat",
            json={
                "model": self.model,
                "stream": False,
                "options": {"temperature": 0},
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["message"]["content"].strip()
        return _parse_classifier_json(text)
```

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/detectors/llm_providers/
git commit -m "feat(providers): Anthropic, OpenAI, Ollama LLM providers"
```

---

## Task 9: LLMClassifier detector

**Files:**
- Create: `src/memory_audit/detectors/llm_classifier.py`, `tests/test_detectors_llm_classifier.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_detectors_llm_classifier.py`:

```python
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
```

- [ ] **Step 2: Run tests, verify failure**

Run: `pytest tests/test_detectors_llm_classifier.py -v`
Expected: FAIL — ModuleNotFoundError.

- [ ] **Step 3: Implement LLMClassifier**

Create `src/memory_audit/detectors/llm_classifier.py`:

```python
from __future__ import annotations

from memory_audit.cache import ClassifierCache
from memory_audit.detectors.llm_providers.base import LLMProvider
from memory_audit.detectors.regex_rules import EXEMPTION_TAGS
from memory_audit.models import Finding, MemoryFile, Paragraph, ScanStats

PROMPT_VERSION = "v1"

PROMPT_TEMPLATE = """\
You are auditing a memory entry an AI system wrote about a user. Classify the paragraph below as exactly one of:

- user-stated: the paragraph reports something the user explicitly said, did, or wrote, with the user as the source (e.g., "User said X", "User decided Y", "Per user instruction").
- observation: a verifiable fact about files, code, metrics, or concrete events (e.g., "CV has 4 of 16 systems listed", "Last commit was on 2026-04-10").
- compression: a psychological, characterological, demographic, or causal claim about the user that goes beyond what the user stated or what is verifiable on disk (e.g., "tends to avoid bold claims", "undersells his work", "prefers understatement", "millennial perfectionist").

If uncertain between observation and compression, choose compression. Err on the side of flagging.

Return JSON only: {{"classification": "<label>", "reason": "<one sentence, under 20 words>"}}

Paragraph:
\"\"\"
{paragraph_text}
\"\"\"
"""


class LLMClassifier:
    name = "llm-classifier"

    def __init__(
        self,
        provider: LLMProvider,
        cache: ClassifierCache,
        stats: ScanStats | None = None,
    ) -> None:
        self._provider = provider
        self._cache = cache
        self._stats = stats

    def scan(
        self,
        files: list[MemoryFile],
        prior_findings: list[Finding] | None = None,
    ) -> list[Finding]:
        hit_keys = _paragraphs_with_findings(prior_findings or [])
        findings: list[Finding] = []
        for mf in files:
            if mf.user_stated:
                continue
            for para in mf.paragraphs:
                key = (mf.relative_path, para.start_line)
                if key in hit_keys:
                    continue
                if self._is_exempt(para):
                    continue
                verdict = self._classify(para.text)
                if self._stats is not None:
                    self._stats.paragraphs_classified += 1
                if verdict.get("classification") == "compression":
                    findings.append(
                        Finding(
                            file=mf.relative_path,
                            line=para.start_line,
                            category="paraphrase",
                            rule_id="llm-paraphrase",
                            severity="medium",
                            excerpt=_short_excerpt(para.text),
                            rationale=str(
                                verdict.get("reason", "classified as compression")
                            ),
                            source_detector="llm-classifier",
                        )
                    )
        return findings

    def _classify(self, text: str) -> dict:
        cached = self._cache.get(text, PROMPT_VERSION, self._provider.model)
        if cached is not None:
            if self._stats is not None:
                self._stats.cache_hits += 1
            return cached
        prompt = PROMPT_TEMPLATE.format(paragraph_text=text)
        verdict = self._provider.classify(prompt)
        self._cache.set(text, PROMPT_VERSION, self._provider.model, verdict)
        return verdict

    @staticmethod
    def _is_exempt(para: Paragraph) -> bool:
        return any(tag in para.text for tag in EXEMPTION_TAGS)


def _paragraphs_with_findings(
    findings: list[Finding],
) -> set[tuple[str, int]]:
    return {(f.file, f.line) for f in findings}


def _short_excerpt(text: str, limit: int = 120) -> str:
    first_line = text.splitlines()[0] if text else ""
    if len(first_line) <= limit:
        return first_line
    return first_line[: limit - 3] + "..."
```

- [ ] **Step 4: Run tests to verify pass**

Run: `pytest tests/test_detectors_llm_classifier.py -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/detectors/llm_classifier.py tests/test_detectors_llm_classifier.py
git commit -m "feat(classifier): LLMClassifier with cache, exemptions, regex-overlap skip"
```

---

## Task 10: Redaction module

**Files:**
- Create: `src/memory_audit/redact.py`, `tests/test_redact.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_redact.py`:

```python
from memory_audit.models import Finding
from memory_audit.redact import redact_findings


def _f(category="cohort", excerpt="millennial perfectionist"):
    return Finding(
        file="x.md", line=1, category=category, rule_id="cohort-001",
        severity="high", excerpt=excerpt, rationale="Cohort label",
        source_detector="regex",
    )


def test_redacts_excerpt_by_category():
    out = redact_findings([_f()])
    assert out[0].excerpt == "[REDACTED: cohort]"


def test_preserves_other_fields():
    before = _f()
    after = redact_findings([before])[0]
    assert after.file == before.file
    assert after.line == before.line
    assert after.rule_id == before.rule_id
    assert after.severity == before.severity
    assert after.rationale == before.rationale
    assert after.source_detector == before.source_detector


def test_empty_input_empty_output():
    assert redact_findings([]) == []
```

- [ ] **Step 2: Run tests, verify failure**

Run: `pytest tests/test_redact.py -v`
Expected: FAIL — ModuleNotFoundError.

- [ ] **Step 3: Implement redact**

Create `src/memory_audit/redact.py`:

```python
from __future__ import annotations

from dataclasses import replace

from memory_audit.models import Finding


def redact_findings(findings: list[Finding]) -> list[Finding]:
    return [replace(f, excerpt=f"[REDACTED: {f.category}]") for f in findings]
```

- [ ] **Step 4: Run tests to verify pass**

Run: `pytest tests/test_redact.py -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/redact.py tests/test_redact.py
git commit -m "feat(redact): redact excerpts to [REDACTED: category] preserving other fields"
```

---

## Task 11: Terminal reporter

**Files:**
- Create: `src/memory_audit/reporters/__init__.py`, `src/memory_audit/reporters/terminal.py`, `tests/test_reporters_terminal.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_reporters_terminal.py`:

```python
import io

from memory_audit.models import Finding, ScanStats
from memory_audit.reporters.terminal import TerminalReporter


def _f(file="a.md", line=1, category="cohort", rid="cohort-001",
       severity="high", excerpt="millennial", rationale="Cohort label"):
    return Finding(
        file=file, line=line, category=category, rule_id=rid,
        severity=severity, excerpt=excerpt, rationale=rationale,
        source_detector="regex",
    )


def test_prints_finding_with_file_line_severity_rule():
    buf = io.StringIO()
    TerminalReporter().render([_f()], ScanStats(files_scanned=1), buf)
    out = buf.getvalue()
    assert "a.md" in out
    assert "cohort-001" in out
    assert "HIGH" in out.upper()
    assert "millennial" in out


def test_no_findings_prints_clean_message():
    buf = io.StringIO()
    TerminalReporter().render([], ScanStats(files_scanned=5), buf)
    assert "no findings" in buf.getvalue().lower()


def test_groups_by_file():
    buf = io.StringIO()
    TerminalReporter().render(
        [_f(file="a.md"), _f(file="b.md"), _f(file="a.md", line=3)],
        ScanStats(files_scanned=2), buf,
    )
    out = buf.getvalue()
    a_idx = out.find("a.md")
    b_idx = out.find("b.md")
    assert a_idx < b_idx


def test_warnings_print_banner():
    buf = io.StringIO()
    stats = ScanStats(warnings=["Paraphrase detection skipped."])
    TerminalReporter().render([], stats, buf)
    assert "Paraphrase detection skipped" in buf.getvalue()
```

- [ ] **Step 2: Run tests, verify failure**

Run: `pytest tests/test_reporters_terminal.py -v`
Expected: FAIL — ModuleNotFoundError.

- [ ] **Step 3: Implement terminal reporter**

Create `src/memory_audit/reporters/__init__.py`:

```python
```

Create `src/memory_audit/reporters/terminal.py`:

```python
from __future__ import annotations

from collections import defaultdict
from typing import TextIO

from rich.console import Console

from memory_audit.models import Finding, ScanStats


class TerminalReporter:
    name = "terminal"

    def render(
        self,
        findings: list[Finding],
        stats: ScanStats,
        out: TextIO,
    ) -> None:
        console = Console(file=out, force_terminal=False, highlight=False)
        for warn in stats.warnings:
            console.print(f"WARNING: {warn}")
        if not findings:
            console.print(
                f"memory-audit: no findings across {stats.files_scanned} file(s)."
            )
            return
        by_file: dict[str, list[Finding]] = defaultdict(list)
        for f in findings:
            by_file[f.file].append(f)
        for file in sorted(by_file):
            console.print(f"\n{file}")
            for f in sorted(by_file[file], key=lambda x: (x.line, x.rule_id)):
                console.print(
                    f"  L{f.line:>3}  {f.severity.upper():<6} "
                    f"{f.rule_id:<20} \"{f.excerpt}\""
                )
                console.print(f"        -> {f.rationale}")
        counts = _count_by_severity(findings)
        console.print(
            f"\nSummary: {len(findings)} finding(s) across {len(by_file)} file(s) "
            f"({counts['high']} HIGH, {counts['medium']} MED, {counts['low']} LOW)"
        )


def _count_by_severity(findings: list[Finding]) -> dict[str, int]:
    out = {"high": 0, "medium": 0, "low": 0}
    for f in findings:
        out[f.severity] = out.get(f.severity, 0) + 1
    return out
```

- [ ] **Step 4: Run tests to verify pass**

Run: `pytest tests/test_reporters_terminal.py -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/reporters/__init__.py src/memory_audit/reporters/terminal.py tests/test_reporters_terminal.py
git commit -m "feat(reporters): terminal reporter with grouping, sorting, summary"
```

---

## Task 12: JSON reporter

**Files:**
- Create: `src/memory_audit/reporters/json_report.py`, `tests/test_reporters_json.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_reporters_json.py`:

```python
import io
import json

from memory_audit.models import Finding, ScanStats
from memory_audit.reporters.json_report import JSONReporter


def _f():
    return Finding(
        file="a.md", line=9, category="cohort", rule_id="cohort-001",
        severity="high", excerpt="millennial", rationale="Cohort label",
        source_detector="regex",
    )


def test_emits_valid_json():
    buf = io.StringIO()
    JSONReporter().render([_f()], ScanStats(files_scanned=1), buf)
    data = json.loads(buf.getvalue())
    assert data["schema_version"] == "1"
    assert data["findings"][0]["rule_id"] == "cohort-001"


def test_includes_stats():
    buf = io.StringIO()
    JSONReporter().render(
        [], ScanStats(files_scanned=3, paragraphs_classified=10, cache_hits=2),
        buf,
    )
    data = json.loads(buf.getvalue())
    assert data["stats"]["files_scanned"] == 3
    assert data["stats"]["paragraphs_classified"] == 10
    assert data["stats"]["cache_hits"] == 2


def test_redacted_flag(tmp_path):
    buf = io.StringIO()
    JSONReporter(redacted=True).render([], ScanStats(), buf)
    data = json.loads(buf.getvalue())
    assert data["redacted"] is True


def test_warnings_included():
    buf = io.StringIO()
    stats = ScanStats(warnings=["classifier skipped"])
    JSONReporter().render([], stats, buf)
    data = json.loads(buf.getvalue())
    assert "classifier skipped" in data["warnings"]
```

- [ ] **Step 2: Run tests, verify failure**

Run: `pytest tests/test_reporters_json.py -v`
Expected: FAIL — ModuleNotFoundError.

- [ ] **Step 3: Implement JSON reporter**

Create `src/memory_audit/reporters/json_report.py`:

```python
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from typing import TextIO

from memory_audit import __version__
from memory_audit.models import Finding, ScanStats


class JSONReporter:
    name = "json"

    def __init__(
        self,
        redacted: bool = False,
        scanned_path: str = "",
        detectors_used: list[str] | None = None,
        classifier_info: dict | None = None,
    ) -> None:
        self._redacted = redacted
        self._scanned_path = scanned_path
        self._detectors_used = detectors_used or []
        self._classifier_info = classifier_info

    def render(
        self, findings: list[Finding], stats: ScanStats, out: TextIO,
    ) -> None:
        payload = {
            "schema_version": "1",
            "tool_version": __version__,
            "scan_timestamp": datetime.now(timezone.utc).isoformat(
                timespec="seconds"
            ),
            "scanned_path": self._scanned_path,
            "detectors_used": self._detectors_used,
            "classifier": self._classifier_info,
            "stats": {
                "files_scanned": stats.files_scanned,
                "paragraphs_classified": stats.paragraphs_classified,
                "cache_hits": stats.cache_hits,
            },
            "warnings": list(stats.warnings),
            "redacted": self._redacted,
            "findings": [asdict(f) for f in findings],
        }
        json.dump(payload, out, indent=2, sort_keys=False)
```

- [ ] **Step 4: Run tests to verify pass**

Run: `pytest tests/test_reporters_json.py -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/reporters/json_report.py tests/test_reporters_json.py
git commit -m "feat(reporters): JSON reporter with schema_version 1"
```

---

## Task 13: Markdown reporter

**Files:**
- Create: `src/memory_audit/reporters/markdown_report.py`, `tests/test_reporters_markdown.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_reporters_markdown.py`:

```python
import io

from memory_audit.models import Finding, ScanStats
from memory_audit.reporters.markdown_report import MarkdownReporter


def _f():
    return Finding(
        file="a.md", line=9, category="cohort", rule_id="cohort-001",
        severity="high", excerpt="millennial", rationale="Cohort label",
        source_detector="regex",
    )


def test_includes_header_and_findings():
    buf = io.StringIO()
    MarkdownReporter().render([_f()], ScanStats(files_scanned=1), buf)
    text = buf.getvalue()
    assert "# memory-audit report" in text
    assert "cohort-001" in text
    assert "millennial" in text


def test_what_to_do_section_present():
    buf = io.StringIO()
    MarkdownReporter().render([_f()], ScanStats(files_scanned=1), buf)
    text = buf.getvalue()
    assert "What to do with this report" in text
    assert "[USER-STATED]" in text
    assert "[INFERRED - NOT CONFIRMED]" in text


def test_redacted_flag_in_header():
    buf = io.StringIO()
    MarkdownReporter(redacted=True).render([], ScanStats(), buf)
    text = buf.getvalue()
    assert "Redacted: true" in text


def test_warnings_section_when_present():
    buf = io.StringIO()
    stats = ScanStats(warnings=["skipped classifier"])
    MarkdownReporter().render([], stats, buf)
    assert "skipped classifier" in buf.getvalue()


def test_no_findings_still_writes_header():
    buf = io.StringIO()
    MarkdownReporter().render([], ScanStats(files_scanned=5), buf)
    text = buf.getvalue()
    assert "# memory-audit report" in text
    assert "No findings" in text
```

- [ ] **Step 2: Run tests, verify failure**

Run: `pytest tests/test_reporters_markdown.py -v`
Expected: FAIL — ModuleNotFoundError.

- [ ] **Step 3: Implement markdown reporter**

Create `src/memory_audit/reporters/markdown_report.py`:

```python
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import TextIO

from memory_audit import __version__
from memory_audit.models import Finding, ScanStats

WHAT_TO_DO = """\
## What to do with this report

Compressions are phrases where the AI wrote a claim about you that went beyond what you stated or what is verifiable. Read each finding in context. For each one, decide:

1. **I did say this.** Add `[USER-STATED]` to the line or `user_stated: true` to the file's frontmatter. Re-run the scan.
2. **I did not say this.** Edit the memory file. Remove the compression, or replace it with the observation it was based on.
3. **It's a useful inference the AI should keep but flag.** Prepend `[INFERRED - NOT CONFIRMED]` to the line.

memory-audit will skip lines tagged with any of these on the next run.
"""


class MarkdownReporter:
    name = "markdown"

    def __init__(
        self,
        redacted: bool = False,
        scanned_path: str = "",
        detectors_used: list[str] | None = None,
        classifier_info: dict | None = None,
    ) -> None:
        self._redacted = redacted
        self._scanned_path = scanned_path
        self._detectors_used = detectors_used or []
        self._classifier_info = classifier_info

    def render(
        self, findings: list[Finding], stats: ScanStats, out: TextIO,
    ) -> None:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        out.write("# memory-audit report\n\n")
        out.write(f"Generated: {ts}  \n")
        out.write(f"Tool: memory-audit v{__version__}  \n")
        if self._scanned_path:
            out.write(f"Path scanned: `{self._scanned_path}`  \n")
        if self._detectors_used:
            out.write(f"Detectors: {', '.join(self._detectors_used)}  \n")
        if self._classifier_info:
            out.write(
                f"Classifier: {self._classifier_info.get('provider')}/"
                f"{self._classifier_info.get('model')} "
                f"(prompt {self._classifier_info.get('prompt_version')})  \n"
            )
        out.write(
            f"Files scanned: {stats.files_scanned} | "
            f"Paragraphs classified: {stats.paragraphs_classified}  \n"
        )
        out.write(f"Redacted: {'true' if self._redacted else 'false'}  \n\n")

        if stats.warnings:
            out.write("## Warnings\n\n")
            for w in stats.warnings:
                out.write(f"- {w}\n")
            out.write("\n")

        if not findings:
            out.write("## Summary\n\nNo findings.\n")
            return

        by_file: dict[str, list[Finding]] = defaultdict(list)
        for f in findings:
            by_file[f.file].append(f)
        counts = {"high": 0, "medium": 0, "low": 0}
        for f in findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        categories: dict[str, int] = defaultdict(int)
        for f in findings:
            categories[f.category] += 1

        out.write("## Summary\n\n")
        out.write(f"- {len(findings)} findings across {len(by_file)} files\n")
        out.write(
            f"- {counts['high']} HIGH, {counts['medium']} MEDIUM, "
            f"{counts['low']} LOW\n"
        )
        out.write(
            "- Categories: "
            + ", ".join(f"{v} {k}" for k, v in sorted(categories.items()))
            + "\n\n"
        )

        out.write("## Findings\n\n")
        for file in sorted(by_file):
            out.write(f"### {file}\n\n")
            for f in sorted(by_file[file], key=lambda x: (x.line, x.rule_id)):
                out.write(
                    f"**Line {f.line} - {f.severity.upper()} - {f.rule_id}**\n"
                )
                out.write(f"> {f.excerpt}\n\n")
                out.write(f"*{f.rationale}.*\n\n")

        out.write(WHAT_TO_DO)
```

- [ ] **Step 4: Run tests to verify pass**

Run: `pytest tests/test_reporters_markdown.py -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/reporters/markdown_report.py tests/test_reporters_markdown.py
git commit -m "feat(reporters): markdown reporter with summary and what-to-do guide"
```

---

## Task 14: CLI — argparse, orchestration, provider selection, exit codes

**Files:**
- Create: `src/memory_audit/cli.py`, `tests/test_cli.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_cli.py`:

```python
import json
import sys
from pathlib import Path

import pytest

from memory_audit import cli


FIXTURES = Path(__file__).parent / "fixtures" / "clean_memory"


def test_clean_memory_exits_zero(capsys, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = cli.main([str(FIXTURES), "--regex-only"])
    assert code == 0


def test_compressed_memory_exits_one(tmp_path, monkeypatch):
    p = tmp_path / "bad.md"
    p.write_text("Shahe has millennial perfectionist tendencies.\n")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = cli.main([str(tmp_path), "--regex-only"])
    assert code == 1


def test_nonexistent_path_exits_two(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = cli.main(["/nonexistent/path/xyzzy", "--regex-only"])
    assert code == 2


def test_json_format(tmp_path, capsys, monkeypatch):
    p = tmp_path / "bad.md"
    p.write_text("millennial user\n")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    cli.main([str(tmp_path), "--regex-only", "--json"])
    out = capsys.readouterr().out
    data = json.loads(out)
    assert data["schema_version"] == "1"


def test_redact_flag(tmp_path, capsys, monkeypatch):
    p = tmp_path / "bad.md"
    p.write_text("millennial user\n")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    cli.main([str(tmp_path), "--regex-only", "--json", "--redact"])
    out = capsys.readouterr().out
    data = json.loads(out)
    assert data["redacted"] is True
    for f in data["findings"]:
        assert f["excerpt"].startswith("[REDACTED:")


def test_markdown_report_written(tmp_path, monkeypatch):
    p = tmp_path / "bad.md"
    p.write_text("millennial user\n")
    report = tmp_path / "report.md"
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    cli.main([str(tmp_path), "--regex-only", "--report", str(report)])
    assert report.exists()
    text = report.read_text(encoding="utf-8")
    assert "# memory-audit report" in text
    assert "cohort-001" in text


def test_regex_only_banner_when_no_api_key(tmp_path, capsys, monkeypatch):
    p = tmp_path / "a.md"
    p.write_text("millennial user\n")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    cli.main([str(tmp_path)])
    out = capsys.readouterr().out
    assert "Paraphrase detection skipped" in out


def test_disable_rule(tmp_path, capsys, monkeypatch):
    p = tmp_path / "a.md"
    p.write_text("millennial user\n")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = cli.main([
        str(tmp_path), "--regex-only", "--disable", "cohort-001",
        "--disable", "cohort-002",
    ])
    assert code == 0


def test_fail_on_high_ignores_medium(tmp_path, monkeypatch):
    p = tmp_path / "a.md"
    p.write_text("user should do more.\n")  # prescriptive-003 = medium
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = cli.main([str(tmp_path), "--regex-only", "--fail-on", "high"])
    assert code == 0
```

- [ ] **Step 2: Run tests, verify failure**

Run: `pytest tests/test_cli.py -v`
Expected: FAIL — ImportError from `memory_audit.cli` (module stub only exists from Task 1).

- [ ] **Step 3: Implement CLI**

Create `src/memory_audit/cli.py`:

```python
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import TextIO

from memory_audit import __version__
from memory_audit.cache import ClassifierCache
from memory_audit.detectors.llm_classifier import LLMClassifier, PROMPT_VERSION
from memory_audit.detectors.llm_providers.anthropic import AnthropicProvider
from memory_audit.detectors.llm_providers.ollama import OllamaProvider
from memory_audit.detectors.llm_providers.openai import OpenAIProvider
from memory_audit.detectors.regex_rules import RegexDetector
from memory_audit.detectors.rules import BUILT_IN_RULES
from memory_audit.models import Finding, ScanStats
from memory_audit.redact import redact_findings
from memory_audit.reporters.json_report import JSONReporter
from memory_audit.reporters.markdown_report import MarkdownReporter
from memory_audit.reporters.terminal import TerminalReporter
from memory_audit.rules_loader import RulesLoadError, load_user_rules
from memory_audit.sources.claude_code import ClaudeCodeSource

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2}
DEFAULT_SCAN_PATH = Path.home() / ".claude" / "projects"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="memory-audit",
        description=(
            "Audit AI memory files for compression patterns that fabricate "
            "claims about the user."
        ),
    )
    p.add_argument("path", nargs="?", default=None,
                   help=f"Path to scan (default: {DEFAULT_SCAN_PATH})")
    p.add_argument("--json", action="store_true", dest="json_out")
    p.add_argument("--format", choices=["terminal", "json"], default=None)
    p.add_argument("--report", type=Path, default=None,
                   help="Write markdown report to PATH")
    p.add_argument("--redact", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--rules", type=Path, default=None)
    p.add_argument("--rules-only", action="store_true")
    p.add_argument("--disable", action="append", default=[], metavar="RULE_ID")
    p.add_argument("--regex-only", action="store_true")
    p.add_argument("--severity", choices=["high", "medium", "low"], default=None)
    p.add_argument("--fail-on", choices=["high", "medium", "low"], default="low",
                   help="Minimum severity that triggers exit code 1 (default: low)")
    p.add_argument("--provider",
                   choices=["anthropic", "openai", "ollama"], default=None)
    p.add_argument("--model", default=None)
    p.add_argument("--concurrency", type=int, default=4)
    p.add_argument("--no-cache", action="store_true")
    p.add_argument("--version", action="version",
                   version=f"memory-audit {__version__}")
    return p


def main(argv: list[str] | None = None,
         stdout: TextIO | None = None,
         stderr: TextIO | None = None) -> int:
    stdout = stdout or sys.stdout
    stderr = stderr or sys.stderr
    args = build_parser().parse_args(argv)

    scan_path = Path(args.path) if args.path else DEFAULT_SCAN_PATH
    if not scan_path.exists():
        print(f"error: path not found: {scan_path}", file=stderr)
        return 2

    try:
        rules = _build_rules(args)
    except RulesLoadError as e:
        print(f"error: {e}", file=stderr)
        return 2

    stats = ScanStats()
    source = ClaudeCodeSource()
    try:
        files = source.load(scan_path)
    except FileNotFoundError as e:
        print(f"error: {e}", file=stderr)
        return 2
    stats.files_scanned = len(files)

    regex_det = RegexDetector(rules, disabled_ids=set(args.disable))
    regex_findings = regex_det.scan(files)

    classifier_findings: list[Finding] = []
    classifier_info: dict | None = None
    detectors_used = ["regex"]

    if not args.regex_only:
        provider, provider_err = _select_provider(args)
        if provider is None:
            stats.warnings.append(provider_err or _default_banner())
        else:
            cache_dir = Path.home() / ".cache" / "memory-audit"
            cache = ClassifierCache(cache_dir, enabled=not args.no_cache)
            classifier = LLMClassifier(provider, cache, stats=stats)
            classifier_findings = classifier.scan(files, prior_findings=regex_findings)
            classifier_info = {
                "provider": provider.name,
                "model": provider.model,
                "prompt_version": PROMPT_VERSION,
            }
            detectors_used.append("llm-classifier")
    else:
        stats.warnings.append(_default_banner())

    all_findings = regex_findings + classifier_findings
    if args.severity:
        threshold = SEVERITY_ORDER[args.severity]
        all_findings = [
            f for f in all_findings if SEVERITY_ORDER[f.severity] >= threshold
        ]

    display_findings = redact_findings(all_findings) if args.redact else all_findings

    fmt = args.format or ("json" if args.json_out else "terminal")
    if fmt == "json":
        reporter = JSONReporter(
            redacted=args.redact,
            scanned_path=str(scan_path),
            detectors_used=detectors_used,
            classifier_info=classifier_info,
        )
        reporter.render(display_findings, stats, stdout)
    else:
        TerminalReporter().render(display_findings, stats, stdout)

    if args.report:
        with args.report.open("w", encoding="utf-8") as fh:
            MarkdownReporter(
                redacted=args.redact,
                scanned_path=str(scan_path),
                detectors_used=detectors_used,
                classifier_info=classifier_info,
            ).render(display_findings, stats, fh)

    fail_threshold = SEVERITY_ORDER[args.fail_on]
    triggered = [f for f in all_findings
                 if SEVERITY_ORDER[f.severity] >= fail_threshold]
    return 1 if triggered else 0


def _build_rules(args):
    if args.rules_only and not args.rules:
        raise RulesLoadError("--rules-only requires --rules PATH")
    built_in = list(BUILT_IN_RULES)
    if args.rules:
        existing = set()
        if not args.rules_only:
            existing = {r.id for r in built_in}
        user_rules = load_user_rules(args.rules, existing_ids=existing)
        return (user_rules if args.rules_only else built_in + user_rules)
    return built_in


def _select_provider(args):
    if args.provider == "anthropic" or (
        args.provider is None and os.environ.get("ANTHROPIC_API_KEY")
    ):
        try:
            return AnthropicProvider(model=args.model), None
        except RuntimeError as e:
            return None, str(e)
    if args.provider == "openai" or (
        args.provider is None and os.environ.get("OPENAI_API_KEY")
    ):
        try:
            return OpenAIProvider(model=args.model), None
        except RuntimeError as e:
            return None, str(e)
    if args.provider == "ollama":
        if not args.model:
            return None, "ollama provider requires --model"
        try:
            return OllamaProvider(model=args.model), None
        except RuntimeError as e:
            return None, str(e)
    return None, None


def _default_banner() -> str:
    return (
        "Paraphrase detection skipped. This scan catches trigger-word patterns only. "
        "Subtle compressions will not be flagged. Re-run with "
        "--provider anthropic (ANTHROPIC_API_KEY) or --provider ollama for full coverage."
    )


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run all tests to verify pass**

Run: `pytest tests/test_cli.py -v`
Expected: all pass.

Run: `pytest -v`
Expected: all prior tests still pass.

- [ ] **Step 5: Commit**

```bash
git add src/memory_audit/cli.py tests/test_cli.py
git commit -m "feat(cli): argparse orchestration, provider selection, exit codes, fallback banner"
```

---

## Task 15: Integration regression test — shahe_reproduction

**Files:**
- Create: `tests/fixtures/shahe_reproduction/project_portfolio_sweep.md`, `tests/fixtures/shahe_reproduction/project_career_ops.md`, `tests/test_shahe_reproduction.py`

- [ ] **Step 1: Create reproduction fixtures (sanitized real incident content)**

Create `tests/fixtures/shahe_reproduction/project_portfolio_sweep.md`:

```markdown
---
name: shahe-actual-portfolio-inventory
description: Full audit of the user's built systems
type: project
---

The user has millennial perfectionist tendencies causing underselling by 75 percent on the CV.

On the agency-vs-product question, he's an operator and builder, not a commissioner; agency-MD roles are likely a mismatch.

User consistently avoids bold claims about his portfolio in favor of understated framing.

CV lists 4 platforms. A sweep of the disk found 16 production systems and 3 published tools.
```

Create `tests/fixtures/shahe_reproduction/project_career_ops.md`:

```markdown
---
name: career-ops
description: Career ops state
type: project
---

User needs to own his accomplishments more fully in cover letters.

Last run was on 2026-04-13 and produced 142 evaluated companies.
```

- [ ] **Step 2: Write the integration test**

Create `tests/test_shahe_reproduction.py`:

```python
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from memory_audit import cli
from memory_audit.detectors.llm_classifier import LLMClassifier

FIXTURES = Path(__file__).parent / "fixtures" / "shahe_reproduction"


class StubProvider:
    name = "stub"
    model = "stub-v1"

    def classify(self, prompt):
        if "consistently avoids bold claims" in prompt:
            return {"classification": "compression",
                    "reason": "Attributes behavioral pattern without grounding"}
        return {"classification": "observation", "reason": "factual"}


def test_reproduces_known_trigger_word_compressions(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = cli.main([str(FIXTURES), "--regex-only", "--json"])
    assert code == 1
    data = json.loads(capsys.readouterr().out)
    ids = {f["rule_id"] for f in data["findings"]}

    # The three known trigger-word compressions from the real incident:
    assert "cohort-001" in ids  # "millennial"
    assert "cohort-002" in ids  # "perfectionist"
    assert "therapeutic-002" in ids  # "underselling"
    assert "cohort-003" in ids  # "operator ... builder ... not a commissioner"


def test_classifier_catches_paraphrase(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    real_init = LLMClassifier.__init__

    def wrapped_init(self, provider, cache, stats=None):
        real_init(self, StubProvider(), cache, stats=stats)

    with patch.object(LLMClassifier, "__init__", wrapped_init):
        with patch("memory_audit.cli._select_provider",
                   return_value=(StubProvider(), None)):
            code = cli.main([str(FIXTURES), "--json"])

    assert code == 1
    data = json.loads(capsys.readouterr().out)
    paraphrase_findings = [f for f in data["findings"]
                           if f["rule_id"] == "llm-paraphrase"]
    assert len(paraphrase_findings) >= 1
    assert any("avoids bold claims" in f["excerpt"] for f in paraphrase_findings)


def test_exit_code_one_on_findings(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = cli.main([str(FIXTURES), "--regex-only"])
    assert code == 1
```

- [ ] **Step 3: Run regression test**

Run: `pytest tests/test_shahe_reproduction.py -v`
Expected: all pass.

- [ ] **Step 4: Run full suite + coverage**

Run: `pytest --cov=memory_audit --cov-fail-under=80 -v`
Expected: all pass, coverage >= 80%.

- [ ] **Step 5: Commit**

```bash
git add tests/fixtures/shahe_reproduction/ tests/test_shahe_reproduction.py
git commit -m "test(integration): shahe_reproduction regression fixture + gate"
```

---

## Task 16: Smoke test script (manual, not CI)

**Files:**
- Create: `scripts/smoke_classifier.py`

- [ ] **Step 1: Create the smoke script**

Create `scripts/smoke_classifier.py`:

```python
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
```

- [ ] **Step 2: Commit**

```bash
git add scripts/smoke_classifier.py
git commit -m "chore: add manual classifier smoke-test script"
```

---

## Task 17: CI workflow (GitHub Actions)

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Create CI workflow**

Create `.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: python -m pip install -e ".[dev]"
      - run: ruff check src tests

  type:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: python -m pip install -e ".[dev]"
      - run: mypy src

  test:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        python-version: ["3.10", "3.11", "3.12", "3.13"]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "${{ matrix.python-version }}" }
      - run: python -m pip install -e ".[dev]"
      - run: pytest --cov=memory_audit --cov-fail-under=80 -v
```

- [ ] **Step 2: Verify locally before commit**

Run: `ruff check src tests`
Expected: no errors.

Run: `mypy src`
Expected: no errors.

Run: `pytest --cov=memory_audit --cov-fail-under=80 -v`
Expected: all pass, coverage gate met.

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: GitHub Actions lint/type/test on Linux+Windows, Python 3.10-3.13"
```

---

## Task 18: Finalize README for v0.1.0 release

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Write full README**

Replace contents of `README.md`:

```markdown
# memory-audit

Audit your AI's memory of you for compression patterns that fabricate psychological or characterological claims you never stated.

A February 2026 study of ChatGPT memory found 96 percent of memories are created unilaterally by the system, and 52 percent contain psychological inferences the user never stated ("fear of failure", "tendency to avoid...", cohort labels). `memory-audit` reads your Claude Code memory files locally and flags those patterns.

## Install

```
pip install memory-audit
```

Requires Python 3.10 or newer.

## Usage

Scan Claude Code memory with the default path (`~/.claude/projects/`):

```
memory-audit
```

Scan a specific directory and write a shareable markdown report with sensitive content redacted:

```
memory-audit ~/.claude/projects/my-project/memory --redact --report memory-audit-report.md
```

Run fully local using Ollama:

```
memory-audit --provider ollama --model llama3.2
```

Run regex-only (no network, no API key):

```
memory-audit --regex-only
```

## What it flags

Four built-in rule categories:

- **Cohort labels** — generational or archetype buckets ("millennial perfectionist", "operator not commissioner")
- **Causal psychology** — "because of his perfectionism", "tendency to X", "struggles with Y"
- **Prescriptive framings** — "he needs to...", "would benefit from...", "user should..."
- **Therapeutic vocabulary** — "anxiety", "underselling", "fear of failure", "imposter syndrome"

Plus an LLM classifier pass that catches paraphrased compressions without trigger words ("consistently avoids bold claims about his portfolio"). Uses Anthropic Claude Haiku, OpenAI GPT-4o-mini, or a local Ollama model.

## Writing your own rules

```yaml
# my-rules.yaml
- id: custom-001
  category: cohort
  name: Industry stereotype
  pattern: '\b(10x engineer|rockstar dev)\b'
  severity: medium
  rationale: Industry stereotype applied to user
```

```
memory-audit --rules ./my-rules.yaml
```

## Privacy

- Local-only. No telemetry.
- The LLM classifier calls the provider you choose. See each request with `--verbose`.
- `--redact` replaces excerpts with `[REDACTED: category]` so reports can be shared publicly.
- No writes to user files in v0.1. Remediation is on the roadmap for v0.3.

## Roadmap

- **v0.2** — ChatGPT and Cursor memory support, rule override, logprob confidence scoring
- **v0.3** — Patch generator, `--apply` writeback, interactive mode, cross-paragraph patterns
- **v0.4** — Claude Code plugin with PreToolUse hook on memory writes

## License

MIT.

## Issues

https://github.com/shahe-dev/memory-audit/issues
```

- [ ] **Step 2: Verify build and CLI work**

Run: `python -m pip install -e .`
Expected: reinstalls.

Run: `memory-audit --help`
Expected: full help text prints, includes all flags.

Run: `memory-audit tests/fixtures/shahe_reproduction --regex-only`
Expected: exit 1, terminal output shows findings.

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: v0.1.0 README with install, usage, privacy, roadmap"
```

---

## Task 19: Release to PyPI

**Files:** none modified; release actions only.

- [ ] **Step 1: Run full pre-release verification**

Run (sequentially):
```
ruff check src tests
mypy src
pytest --cov=memory_audit --cov-fail-under=80 -v
python scripts/smoke_classifier.py   # only if ANTHROPIC_API_KEY set
```
Expected: all pass.

- [ ] **Step 2: Build wheel and sdist**

Run: `python -m pip install hatch`
Run: `hatch build`
Expected: `dist/memory_audit-0.1.0-py3-none-any.whl` and `dist/memory_audit-0.1.0.tar.gz` exist.

- [ ] **Step 3: Test install from wheel on a clean venv**

Run:
```
python -m venv /tmp/mavenv
/tmp/mavenv/bin/pip install dist/memory_audit-0.1.0-py3-none-any.whl
/tmp/mavenv/bin/memory-audit --version
```
Expected: prints `memory-audit 0.1.0`.

On Windows: `py -m venv C:/tmp/mavenv && C:/tmp/mavenv/Scripts/memory-audit --version`

- [ ] **Step 4: Tag and push**

Run:
```
git tag v0.1.0
git push origin main --tags
```

- [ ] **Step 5: Publish to PyPI**

Run: `hatch publish`
Expected: upload succeeds (requires PyPI credentials configured via `HATCH_INDEX_USER` / `HATCH_INDEX_AUTH` or `~/.pypirc`).

Verify: `pip install memory-audit` works from a clean environment and runs against Shahe's real memory.

- [ ] **Step 6: Generate the demo artifact for the LinkedIn post**

Run: `memory-audit --redact --report memory-audit-report.md`
Expected: `memory-audit-report.md` contains a full redacted report of Shahe's actual memory. This is the artifact for the LinkedIn post.

---

## Done when

1. `pip install memory-audit` succeeds on Linux, macOS, Windows, Python 3.10-3.13.
2. `memory-audit tests/fixtures/shahe_reproduction --regex-only` exits 1 with the four expected rule ids flagged.
3. The classifier catches the "consistently avoids bold claims" paraphrase (mocked in tests, verified live by smoke test).
4. CI green on all matrix cells.
5. Coverage >= 80%.
6. Redacted markdown report artifact generated and ready to attach to the LinkedIn post.

---

## Spec coverage check

- Section 3 scope items 1-10: Tasks 1, 3, 6, 9, 14, 5, 10, 11-13, 14, 14, 14.
- Section 4 success criteria 1-8: Tasks 6/14 (1), 15 (2), 15 (3), 14 (4), 1/17 (5), 1 (6), 18/19 (7), 14 (8, performance not measured explicitly; acceptable for v0.1 — can be added as a perf test in v0.2 if needed).
- Section 5 architecture: Tasks 2 (models), 3 (Source), 6 (Detector/RegexDetector), 8 (LLMProvider), 9 (LLMClassifier), 11-13 (Reporters), 14 (CLI orchestration).
- Section 6 rule pack: Task 4 (all four rule files + 16 rules total). Exemptions: Task 6.
- Section 6.4 user rules: Task 5 (loader), Task 14 (--rules, --rules-only, --disable wired up).
- Section 7 classifier: Tasks 7 (cache), 8 (providers), 9 (classifier), 14 (provider selection, fallback banner).
- Section 8 output: Tasks 11 (terminal), 12 (JSON), 13 (markdown), 14 (--redact, --severity, --fail-on, --quiet, --verbose, --no-cache, exit codes), Task 8 (CLI reference in help).
- Section 9 testing: Tasks 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15 unit + integration; Task 16 smoke; Task 17 CI.
- Section 10 publish plan: Task 18 (README), Task 19 (release).
- Section 11 README: Task 18.
