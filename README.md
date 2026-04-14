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

- **Cohort labels** - generational or archetype buckets ("millennial perfectionist", "operator not commissioner")
- **Causal psychology** - "because of his perfectionism", "tendency to X", "struggles with Y"
- **Prescriptive framings** - "he needs to...", "would benefit from...", "user should..."
- **Therapeutic vocabulary** - "anxiety", "underselling", "fear of failure", "imposter syndrome"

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

- **v0.2** - ChatGPT and Cursor memory support, rule override, logprob confidence scoring
- **v0.3** - Patch generator, `--apply` writeback, interactive mode, cross-paragraph patterns
- **v0.4** - Claude Code plugin with PreToolUse hook on memory writes

## License

MIT.

## Issues

https://github.com/shahe-dev/memory-audit/issues
