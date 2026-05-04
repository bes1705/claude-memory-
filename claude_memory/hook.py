# -*- coding: utf-8 -*-
"""
claude-memory — Stop Hook Entry Point
Called by Claude Code when a session ends.
Reads session transcript from stdin, synthesizes memories.
"""
import sys, io, json, logging
from pathlib import Path

LOG_FILE = Path.home() / ".claude" / "memories" / "hook.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=str(LOG_FILE), level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s", encoding="utf-8")
log = logging.getLogger("claude_memory.hook")


def main():
    if sys.platform == "win32":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    try:
        raw  = sys.stdin.read().strip()
        data = json.loads(raw) if raw else {}

        transcript_path = data.get("transcript_path", "")
        session_id      = data.get("session_id", "unknown")
        log.info(f"Stop hook — session {session_id} — transcript: {transcript_path}")

        # Resolve memory directory from transcript path or use default
        memory_dir = _resolve_memory_dir(transcript_path)
        memory_dir.mkdir(parents=True, exist_ok=True)

        from claude_memory.synthesizer import synthesize
        created = synthesize(transcript_path, memory_dir)

        if created:
            log.info(f"Created {len(created)} memories in {memory_dir}")
            for m in created:
                log.info(f"  [{m['type']}] {m['filename']}")
        else:
            log.info("No new memories this session")

        from claude_memory.pruner import prune
        pruned = prune(memory_dir)
        if pruned:
            log.info(f"Pruned {pruned} expired memories")

    except Exception as e:
        log.error(f"Hook error: {e}", exc_info=True)


def _resolve_memory_dir(transcript_path: str) -> Path:
    """Resolve the memory directory from the transcript path."""
    if transcript_path:
        p = Path(transcript_path).expanduser()
        # .claude/projects/<hash>/conversations/xxx.jsonl → .claude/projects/<hash>/memory/
        if "projects" in p.parts:
            idx = list(p.parts).index("projects")
            project_dir = Path(*p.parts[:idx+2])
            return project_dir / "memory"
    return Path.home() / ".claude" / "memories"


if __name__ == "__main__":
    main()
