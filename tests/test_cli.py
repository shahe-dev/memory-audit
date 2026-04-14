import json
from pathlib import Path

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


def test_severity_filter_does_not_affect_fail_on(tmp_path, monkeypatch):
    p = tmp_path / "a.md"
    p.write_text("user should do more.\n")  # prescriptive-003 = medium
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    # Severity filter hides the finding from display, but fail-on is "low"
    # so the medium finding still triggers exit code 1.
    code = cli.main([
        str(tmp_path), "--regex-only",
        "--severity", "high", "--fail-on", "low",
    ])
    assert code == 1


def test_severity_filter_hides_lower_findings_from_display(tmp_path, capsys, monkeypatch):
    p = tmp_path / "a.md"
    p.write_text("user should do more.\n")  # prescriptive-003 = medium
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    cli.main([
        str(tmp_path), "--regex-only", "--json",
        "--severity", "high",
    ])
    data = json.loads(capsys.readouterr().out)
    assert data["findings"] == []
