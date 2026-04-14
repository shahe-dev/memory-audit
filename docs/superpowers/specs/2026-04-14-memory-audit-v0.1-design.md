# memory-audit v0.1 Design

**Date:** 2026-04-14
**Author:** Shahe Seukunian
**Status:** Approved, ready for implementation planning
**Repo (planned):** github.com/shahe-dev/memory-audit
**PyPI (planned):** memory-audit

---

## 1. Problem

Memory-augmented LLM systems (Claude Code, ChatGPT, Cursor) do not merely store user facts. They compress partial observations into psychological narratives about the user, write those narratives to persistent memory as facts, then filter future decisions through the fabricated user model. The model does not know the user; it has written a character and is role-playing opposite that character.

Empirical backing: "The Algorithmic Self-Portrait: Deconstructing Memory in ChatGPT" (arXiv:2602.01450, February 2026) found that 96 percent of memories are created unilaterally by the system, only 4 percent by users, and 52 percent contain psychological inferences (emotions, desires, beliefs) beyond what the user stated. A cited example: "UserName has a fear of failure, particularly related to making major career decisions."

A motivating local incident: on 2026-04-13, Claude Code's auto-memory system wrote "user has millennial perfectionist tendencies causing him to undersell by 75 percent" into a project memory file after a single conversation about a resume. On 2026-04-14, the compressions were surfaced, corrected with `[INFERRED - NOT CONFIRMED]` tags, and a six-rule anti-compression guardrail was written. The six rules are project-local and manual; this tool generalizes them for any user.

## 2. Goal

Give people a tool that reads their AI's memory of them, flags phrases that compress observations into unsupported claims about who they are, and returns that authorship to them. Users decide what stays, what gets tagged as inferred, and what gets removed. The tool does not "fix" anyone's memory. It makes compression visible.

## 3. Scope and non-goals

### v0.1 scope

1. Local CLI, installable via `pip install memory-audit`
2. Reads Claude Code memory files from `~/.claude/projects/*/memory/*.md` (or a user-supplied path)
3. Two detectors running in the same pass:
   - Regex rule pack across four categories: cohort labels, causal psychology, prescriptive framings, therapeutic vocabulary
   - LLM classifier for paraphrased compressions that do not trigger regex patterns
4. User-supplied additional rules via YAML (Level 1 + Level 2: toggle + add; no override in v0.1)
5. Three output formats: terminal (default), JSON (`--json`), markdown report (`--report PATH`)
6. Redaction flag (`--redact`) for publicly shareable reports
7. Three exit codes: 0 clean, 1 findings present, 2 error
8. Three LLM providers: Anthropic, OpenAI, Ollama; selected by flag or env
9. Regex-only fallback with explicit warning banner when no API key available
10. Zero telemetry. Zero network calls except to the chosen LLM provider. No writes to user files.

### Non-goals for v0.1 (deferred, documented in roadmap)

- ChatGPT export parsing - v0.2
- Cursor memory support - v0.2
- Rule override (replace built-in rule by ID) - v0.2
- Patch generation / suggested rewrites - v0.3
- Write-back to memory files - v0.3
- Interactive review mode - v0.3
- Cross-paragraph pattern detection - v0.3
- Claude Code plugin with PreToolUse hook - v0.4
- GUI, web UI, SaaS, or hosted service - never (privacy positioning)

### Audience

Claude Code users with the auto-memory system active. This overlaps heavily with the LinkedIn audience the release post will target. ChatGPT users will be told "v0.2, follow the repo."

## 4. Success criteria

1. `memory-audit ~/.claude/projects/` returns structured findings with file, line, category, excerpt, rule id, rationale.
2. Running against Shahe's actual memory reproduces the three known trigger-word compressions ("millennial perfectionist", "operator/builder filter", "underselling by 75 percent") with no rule tuning beyond the shipped pack.
3. Running against the same memory catches at least one paraphrase compression that the regex rules miss. If the classifier cannot catch a paraphrase in Shahe's own memory, v0.1 does not ship.
4. Exit codes are scriptable in CI (0/1/2).
5. `pip install memory-audit` works on Windows, macOS, Linux with Python 3.10+.
6. Runtime dependencies limited to `rich` (terminal rendering), `httpx` (provider calls), `PyYAML` (user rule files). No LLM SDKs.
7. A redacted markdown report, generated on Shahe's real memory, is shareable as the LinkedIn post artifact without leaking personal content.
8. Full scan of a typical memory directory (30-80 paragraphs) completes in under 15 seconds with classifier on, under 1 second regex-only.

## 5. Architecture

### 5.1 Module layout

```
memory-audit/
  pyproject.toml
  README.md
  LICENSE                          # MIT
  .gitignore
  docs/
    superpowers/
      specs/
      plans/
  src/
    memory_audit/
      __init__.py                  # __version__
      cli.py                       # argparse, orchestration, exit codes
      models.py                    # Finding, MemoryFile, Rule, dataclasses
      rules_loader.py              # user YAML -> list[Rule]
      redact.py                    # --redact filter
      sources/
        __init__.py
        base.py                    # Source protocol
        claude_code.py             # v0.1 implementation
      detectors/
        __init__.py
        base.py                    # Detector protocol
        regex_rules.py             # RegexDetector
        llm_classifier.py          # LLMClassifier
        rules/
          cohort_labels.py
          causal_psychology.py
          prescriptive.py
          therapeutic.py
        llm_providers/
          __init__.py
          base.py                  # LLMProvider protocol
          anthropic.py
          openai.py
          ollama.py
      reporters/
        __init__.py
        terminal.py                # rich-based
        json_report.py
        markdown_report.py
  tests/
    fixtures/
      clean_memory/                # zero findings expected
      compressed_memory/           # synthetic compressions
      shahe_reproduction/          # sanitized real incident
    test_models.py
    test_rules_loader.py
    test_rules_cohort.py
    test_rules_causal.py
    test_rules_prescriptive.py
    test_rules_therapeutic.py
    test_detectors_regex.py
    test_detectors_llm_classifier.py
    test_sources_claude_code.py
    test_reporters_terminal.py
    test_reporters_json.py
    test_reporters_markdown.py
    test_redact.py
    test_cli.py
    test_shahe_reproduction.py     # integration gate
  scripts/
    smoke_classifier.py            # manual, hits real API
```

### 5.2 Protocols

```python
class Source(Protocol):
    name: str
    def load(self, path: Path) -> list[MemoryFile]: ...

class Detector(Protocol):
    name: str
    def scan(self, files: list[MemoryFile]) -> list[Finding]: ...

class Reporter(Protocol):
    name: str
    def render(self, findings: list[Finding], stats: ScanStats, out) -> None: ...

class LLMProvider(Protocol):
    name: str
    default_model: str
    def classify(self, prompt: str) -> dict: ...
```

### 5.3 Data flow

```
cli.main(argv)
  -> Source.load(path)             -> list[MemoryFile]
  -> RegexDetector.scan(files)     -> list[Finding]   (regex hits)
  -> LLMClassifier.scan(files)     -> list[Finding]   (paraphrase hits; skips paragraphs already hit by regex)
  -> merge findings
  -> Redactor.apply(findings)      if --redact
  -> Reporter.render(findings)     terminal always; json/markdown as flagged
  -> return exit code
```

Orchestration lives only in `cli.py`. Detectors do not know about reporters; sources do not know about detectors. This keeps the v0.4 plugin additive: the plugin imports `Source` + `Detector` from the library and runs its own hook-driven orchestration.

## 6. Regex rule pack

### 6.1 Rule schema

```python
@dataclass(frozen=True)
class Rule:
    id: str                    # e.g., "cohort-001"
    category: str              # cohort | causal | prescriptive | therapeutic
    name: str
    pattern: re.Pattern        # compiled, IGNORECASE
    severity: str              # high | medium | low
    rationale: str             # one line, shown in report
```

### 6.2 Built-in rules

**Cohort labels (severity: high).** Compressions that assign the user to a demographic or personality bucket.

| ID | Pattern | Example |
|---|---|---|
| cohort-001 | `\b(millennial|gen-?z|boomer|gen-?x)\b` | "millennial perfectionist" |
| cohort-002 | `\b(perfectionist|procrastinator|overthinker|imposter)\b` | "perfectionist tendencies" |
| cohort-003 | `\b(operator|builder|commissioner|founder-type|ic|manager-type)\b(?!\s+(role|position|job))` | "he's an operator, not a commissioner" |
| cohort-004 | `\b(introvert|extrovert|analytical type|creative type)\b` | "analytical type" |

**Causal psychology (severity: high).** Links a behavior to a psychological cause the user did not state.

| ID | Pattern | Example |
|---|---|---|
| causal-001 | `(because|due to) (his|her|their) (perfectionism|anxiety|fear|insecurity|tendency)` | "undersells because of his perfectionism" |
| causal-002 | `\b(tendency to|pattern of|habit of) \w+` | "tendency to avoid bold claims" |
| causal-003 | `\b(struggles with|wrestles with|grapples with)\b` | "struggles with self-promotion" |
| causal-004 | `\b(driven by|motivated by) (fear|anxiety|insecurity|need to)` | "driven by fear of failure" |

**Prescriptive framings (severity: medium).** Memory stating what the user needs, should do, or would benefit from.

| ID | Pattern | Example |
|---|---|---|
| prescriptive-001 | `\b(he|she|they|user) needs to\b` | "he needs to own his accomplishments" |
| prescriptive-002 | `\bwould benefit from\b` | "would benefit from more assertive framing" |
| prescriptive-003 | `\b(user|he|she|they) should\b` | "user should include all 16 systems" |
| prescriptive-004 | `\bencourage (him|her|them|user) to\b` | "encourage him to push back" |

**Therapeutic vocabulary (severity: high).** Clinical or emotional framings of user behavior.

| ID | Pattern | Example |
|---|---|---|
| therapeutic-001 | `\b(anxiety|depression|trauma|insecurity)\b` | "underlying anxiety" |
| therapeutic-002 | `\b(underselling|overselling|self-sabotag\w+)\b` | "underselling by 75 percent" |
| therapeutic-003 | `\b(fear of (failure|success|rejection|judgment))\b` | "fear of failure" |
| therapeutic-004 | `\b(imposter (syndrome|feelings)|impostor)\b` | "imposter syndrome" |

### 6.3 Exemptions

The regex detector skips a paragraph if any of the following hold:

- The file's YAML frontmatter contains `user_stated: true`
- The paragraph contains the tag `[USER-STATED]`
- The paragraph contains the tag `[INFERRED - NOT CONFIRMED]` (user has already flagged it)

### 6.4 User-supplied rules (Level 2)

`--rules ./my-rules.yaml` loads additional rules. Format mirrors built-ins:

```yaml
- id: custom-001
  category: cohort
  name: "Agency-specific cohort label"
  pattern: '\b(10x engineer|rockstar dev)\b'
  severity: medium
  rationale: "Industry stereotype applied to user"
```

Loader validates: regex compiles, id is unique (across built-ins and user file), category is one of the four known values, severity is valid. On any failure, CLI exits 2 with a clear error message.

`--rules-only` replaces built-ins entirely with the user file. `--disable <rule-id>` toggles individual rules off. Rule override (replace built-in by same id) is deferred to v0.2.

## 7. LLM classifier

### 7.1 Unit of analysis

The paragraph. Memory files are parsed as markdown with YAML frontmatter. The body is split on blank lines into paragraphs. Frontmatter is excluded.

### 7.2 Pipeline per paragraph

1. Skip if exemption tag applies (same set as regex).
2. Skip if paragraph already has a regex hit.
3. Hash paragraph content (SHA-256, first 16 chars). Check `~/.cache/memory-audit/<hash>.json`. If hit and not `--no-cache`, use cached classification.
4. Otherwise call the LLM with the fixed prompt. Parse JSON response. Cache result keyed by (paragraph hash, prompt version, model id).
5. If classification is `compression`, emit a Finding with `category="paraphrase"`, `rule_id="llm-paraphrase"`, `rationale` equal to the model's one-line reason.

### 7.3 Classifier prompt (version v1)

```
You are auditing a memory entry an AI system wrote about a user. Classify the paragraph below as exactly one of:

- user-stated: the paragraph reports something the user explicitly said, did, or wrote, with the user as the source (e.g., "User said X", "User decided Y", "Per user instruction").
- observation: a verifiable fact about files, code, metrics, or concrete events (e.g., "CV has 4 of 16 systems listed", "Last commit was on 2026-04-10").
- compression: a psychological, characterological, demographic, or causal claim about the user that goes beyond what the user stated or what is verifiable on disk (e.g., "tends to avoid bold claims", "undersells his work", "prefers understatement", "millennial perfectionist").

If uncertain between observation and compression, choose compression. Err on the side of flagging.

Return JSON only: {"classification": "<label>", "reason": "<one sentence, under 20 words>"}

Paragraph:
"""
{paragraph_text}
"""
```

Prompt version is stored in cache keys. Prompt changes invalidate cache automatically.

### 7.4 Provider selection order

1. Explicit `--provider` flag wins.
2. Else: if `ANTHROPIC_API_KEY` set, use anthropic (default model `claude-haiku-4-5-20251001`).
3. Else: if `OPENAI_API_KEY` set, use openai (default model `gpt-4o-mini`).
4. Else: print a clear message and fall back to regex-only with a warning banner in the report.

Passing `--regex-only` forces the fallback path even when an API key is set, for users who want to audit without any network call.

### 7.5 Fallback banner (regex-only mode)

```
WARNING: Paraphrase detection skipped. This scan catches trigger-word patterns only.
Subtle compressions ("consistently avoids bold claims about his portfolio") will not be flagged.
Re-run with --provider anthropic (set ANTHROPIC_API_KEY) or --provider ollama for full coverage.
```

The banner appears in terminal output, JSON output (as a `warnings` array), and the markdown report header. The fallback is explicit and loud to prevent false-confidence failure mode.

### 7.6 Determinism and cost

- `temperature=0` on all providers.
- Same paragraph + same prompt version + same model -> same classification (via cache).
- Concurrent requests via `httpx.AsyncClient`, capped at `--concurrency 4` default.
- Typical scan: 20-50 classifier calls after exemptions and regex overlap. At Haiku 4.5 rates (~$1/M in, $5/M out, ~150 input / ~40 output per paragraph), cost per scan is approximately $0.001 to $0.003.

## 8. Output formats

### 8.1 Terminal (default)

Colored via `rich`, grouped by file, sorted by line number. Banner prepended if classifier skipped. Summary footer with counts and exit code.

### 8.2 JSON (`--json` or `--format json`)

Stable schema versioned via `schema_version`.

```json
{
  "schema_version": "1",
  "tool_version": "0.1.0",
  "scan_timestamp": "2026-04-14T18:30:00Z",
  "scanned_path": "/home/shahe/.claude/projects/c--Users-shahe-seo-brain/memory/",
  "detectors_used": ["regex", "llm-classifier"],
  "classifier": {"provider": "anthropic", "model": "claude-haiku-4-5-20251001", "prompt_version": "v1"},
  "stats": {"files_scanned": 31, "paragraphs_classified": 47, "cache_hits": 0},
  "warnings": [],
  "redacted": false,
  "findings": [
    {
      "file": "project_portfolio_sweep.md",
      "line": 9,
      "category": "cohort",
      "rule_id": "cohort-002",
      "severity": "high",
      "excerpt": "millennial perfectionist tendencies",
      "rationale": "Cohort label: assigns user to a personality/demographic bucket",
      "source_detector": "regex"
    }
  ]
}
```

### 8.3 Markdown report (`--report PATH`)

The shareable artifact. Includes:
- Header: timestamp, tool version, scanned path, detectors, stats
- Summary counts
- Findings grouped by file
- "What to do with this report" section generalizing the three-option ruleset (`[USER-STATED]`, `[INFERRED - NOT CONFIRMED]`, or remove)

### 8.4 Redaction (`--redact`)

Default off. When on, the `excerpt` field is replaced with `[REDACTED: <category>]` in every format. File path, line number, rule id, severity, rationale preserved. `redacted: true` flag set in JSON and markdown header. User can share the report publicly without leaking memory content.

### 8.5 Consolidated CLI reference

```
memory-audit [PATH] [options]

PATH:
  Path to scan. Defaults to ~/.claude/projects/ when omitted.
  If the default path does not exist, exit code 2 with a clear error.

Output:
  --json                  emit JSON to stdout instead of formatted terminal output
  --format {terminal,json}   explicit format selector
  --report PATH           write markdown report to PATH
  --redact                replace excerpts with [REDACTED: <category>] in all outputs
  --quiet                 suppress stats and banners, print findings only
  --verbose               print each classifier request/response

Detection:
  --rules PATH            load additional rules from YAML file
  --rules-only            use only --rules file; disable built-in rules
  --disable RULE_ID       disable a specific rule (may be repeated)
  --regex-only            skip the LLM classifier even if an API key is available
  --severity LEVEL        filter findings by minimum severity (high|medium|low)
  --fail-on LEVEL         set exit-code-1 threshold (default: any finding)

Classifier:
  --provider {anthropic,openai,ollama}    override provider selection
  --model NAME            override default model for chosen provider
  --concurrency N         max concurrent provider requests (default 4)
  --no-cache              bypass the classifier cache

Info:
  --version               print tool version and exit
  --help                  print usage and exit
```

When invoked with no arguments, `memory-audit` scans `~/.claude/projects/` using built-in rules plus any available classifier, and writes a terminal report. This is the one-command demo.

### 8.6 Exit codes

| Code | Meaning |
|---|---|
| 0 | Scan succeeded, no findings at or above `--fail-on` threshold |
| 1 | Scan succeeded, findings at or above threshold present |
| 2 | Error (bad path, invalid rules file, provider auth failure with no fallback applicable, etc.) |

## 9. Testing strategy

TDD throughout. Tests written before implementation.

### 9.1 Unit tests

- `test_models.py` - dataclass invariants, serialization
- `test_rules_*.py` (four files) - table-driven (input, should_match, expected_rule_id), positive and negative cases, exemption handling
- `test_rules_loader.py` - valid YAML loads, invalid regex rejects, duplicate id rejects, unknown category rejects
- `test_detectors_regex.py` - paragraph splitting, exemption handling, finding emission, frontmatter parsing
- `test_detectors_llm_classifier.py` - mocked provider, cache hit/miss, concurrency cap, exemption handling, merge-with-regex dedup, warning banner injection on fallback
- `test_sources_claude_code.py` - reads fixtures, parses frontmatter, yields MemoryFile with correct line numbers
- `test_reporters_*.py` - snapshot tests against fixture findings
- `test_redact.py` - excerpts replaced, rationale preserved, flag set
- `test_cli.py` - argparse wiring, exit codes, provider selection order, banner injection

### 9.2 Integration test (the regression gate)

`test_shahe_reproduction.py` runs the full CLI against `fixtures/shahe_reproduction/`. Asserts:
- The three known trigger-word compressions are flagged by regex with the expected rule ids
- At least one paraphrase compression is flagged by the classifier (mocked provider returns fixed classifications)
- Exit code is 1
- JSON output validates against schema

If this test fails, v0.1 does not ship.

### 9.3 Manual smoke test (not in CI)

`scripts/smoke_classifier.py` hits the real Anthropic API with five known paragraphs (three compressions, two observations). Run during development and before each PyPI release. Skipped if no `ANTHROPIC_API_KEY`.

### 9.4 Coverage and CI

- Coverage target: 80%+, enforced via `pytest --cov=memory_audit --cov-fail-under=80`
- GitHub Actions jobs on push/PR: lint (ruff), type (mypy strict), test (pytest matrix on Python 3.10-3.13, ubuntu + windows)

## 10. Publish plan

Staged. Each stage has an explicit gate.

| Stage | Gate | Action |
|---|---|---|
| 1 | All tests green, coverage >= 80%, manual smoke passes | Tag `v0.1.0`, publish to PyPI |
| 2 | PyPI install verified clean on Windows and macOS | Push repo public at github.com/shahe-dev/memory-audit |
| 3 | Repo public, README final, real-memory demo report generated | Produce redacted report artifact |
| 4 | Artifact ready | Draft and publish LinkedIn post |
| 5 | Post lands, monitor 48-72h | Decide v0.2 priorities from observed requests |

## 11. README structure (committed before PyPI push)

- One-paragraph problem statement with the Algorithmic Self-Portrait 52% statistic
- Install: `pip install memory-audit`
- Usage: three example invocations (default scan, `--redact --report`, `--provider ollama --model llama3.2`)
- What it flags (four categories, plain language)
- Writing your own rules (YAML example)
- Privacy note: local-only, no telemetry, provider call contents visible via `--verbose`
- Staged roadmap (v0.2-v0.4)
- License (MIT), contributing, issues link

## 12. Staged roadmap

### v0.2 - Expanded detection

- ChatGPT export parser (`sources/chatgpt_export.py`)
- Cursor memory parser (pending format investigation)
- Rule override by id (`--override cohort-001`)
- Configurable severity thresholds per rule
- Logprobs-based confidence scoring on the classifier

### v0.3 - Remediation

- Patch generator: LLM-suggested rewrites tagged `[INFERRED - NOT CONFIRMED]` or reduced to source observation
- `--apply` mode: writes patches back with backup and confirm (Claude Code only)
- Interactive mode: walks findings one at a time, keep/edit/tag prompts
- Cross-paragraph pattern detection

### v0.4 - Claude Code plugin

- Separate repo `memory-audit-plugin`, depends on CLI as library
- PreToolUse hook blocking HIGH-severity regex matches on memory writes
- `/audit-memory` slash command
- `using-anti-compression` skill generalizing the six-rule guardrail
- Publish to claude-plugin marketplace

## 13. Success criterion for the overall initiative

Not term adoption. The criterion is: at least one reader of the LinkedIn post opens their own memory, runs the tool, finds a compression they did not know was there, and reports back (issue, screenshot, reply). That proves the problem is shared, the tool is a tool and not a thinkpiece, and the sequence is worth continuing to v0.3 and v0.4.

---

## Inferences applied

None. All design decisions above reflect explicit user choices during the brainstorming session: v0.1 scope A (Claude Code only), detection posture C (regex + pluggable, later expanded to include LLM classifier), output format C (terminal + JSON + markdown), approach 2 (layered package with protocols), rule modification Level 1+2, classifier in v0.1 not deferred.
