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
