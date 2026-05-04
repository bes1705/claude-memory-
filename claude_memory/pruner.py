# -*- coding: utf-8 -*-
"""claude-memory — TTL Pruner. Removes expired memory files."""
import re
from pathlib import Path
from datetime import date


def prune(memory_dir: Path) -> int:
    """Delete expired memory files. Returns count of pruned files."""
    today   = date.today()
    pruned  = 0
    for md in memory_dir.glob("*.md"):
        if md.name == "MEMORY.md":
            continue
        try:
            content = md.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"^expires:\s*(.+)$", content, re.MULTILINE)
            if not m or m.group(1).strip() in ("null", ""):
                continue
            expires = date.fromisoformat(m.group(1).strip())
            if expires < today:
                md.unlink()
                pruned += 1
        except Exception:
            pass
    return pruned
