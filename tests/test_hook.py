"""Tests for hook utilities."""
from pathlib import Path
from claude_memory.hook import _resolve_memory_dir


def test_resolve_default_when_empty():
    result = _resolve_memory_dir("")
    assert result == Path.home() / ".claude" / "memories"


def test_resolve_from_projects_path(tmp_path):
    transcript = tmp_path / "projects" / "abc123" / "conversations" / "sess.jsonl"
    transcript.parent.mkdir(parents=True)
    result = _resolve_memory_dir(str(transcript))
    assert result == tmp_path / "projects" / "abc123" / "memory"


def test_resolve_default_when_no_projects_in_path(tmp_path):
    transcript = tmp_path / "some" / "other" / "path.jsonl"
    result = _resolve_memory_dir(str(transcript))
    assert result == Path.home() / ".claude" / "memories"
