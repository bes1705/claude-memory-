"""Tests for the TTL pruner."""
import pytest
from pathlib import Path
from datetime import date, timedelta
from claude_memory.pruner import prune


def _write_memory(path: Path, expires: str | None = None, content: str = "body"):
    frontmatter = "---\nname: test\ntype: project\n"
    if expires is not None:
        frontmatter += f"expires: {expires}\n"
    frontmatter += "---\n" + content
    path.write_text(frontmatter, encoding="utf-8")


def test_prune_expired(tmp_path):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    f = tmp_path / "old_memory.md"
    _write_memory(f, expires=yesterday)
    pruned = prune(tmp_path)
    assert pruned == 1
    assert not f.exists()


def test_prune_future_not_deleted(tmp_path):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    f = tmp_path / "fresh_memory.md"
    _write_memory(f, expires=tomorrow)
    pruned = prune(tmp_path)
    assert pruned == 0
    assert f.exists()


def test_prune_no_expiry_kept(tmp_path):
    f = tmp_path / "permanent.md"
    _write_memory(f, expires=None)
    pruned = prune(tmp_path)
    assert pruned == 0
    assert f.exists()


def test_prune_null_expiry_kept(tmp_path):
    f = tmp_path / "user_pref.md"
    _write_memory(f, expires="null")
    pruned = prune(tmp_path)
    assert pruned == 0
    assert f.exists()


def test_prune_skips_memory_md(tmp_path):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    index = tmp_path / "MEMORY.md"
    _write_memory(index, expires=yesterday)
    pruned = prune(tmp_path)
    assert pruned == 0
    assert index.exists()


def test_prune_multiple(tmp_path):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    _write_memory(tmp_path / "expired1.md", expires=yesterday)
    _write_memory(tmp_path / "expired2.md", expires=yesterday)
    _write_memory(tmp_path / "fresh.md", expires=tomorrow)
    pruned = prune(tmp_path)
    assert pruned == 2
    assert (tmp_path / "fresh.md").exists()
