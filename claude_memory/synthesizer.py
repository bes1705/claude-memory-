# -*- coding: utf-8 -*-
"""
claude-memory — Core Synthesizer
Reads the Claude Code session transcript and synthesizes durable memories.
Router: Haiku (cloud) → Ollama (local fallback)
"""
import os, re, json, logging
from pathlib import Path
from datetime import date, timedelta

log = logging.getLogger("claude_memory")

MEMORY_SCHEMA = {
    "user":      {"ttl_days": None},
    "feedback":  {"ttl_days": None},
    "project":   {"ttl_days": 90},
    "reference": {"ttl_days": 180},
}

OLLAMA_MODELS = ["gemma3:12b", "gemma3", "llama3.2", "llama3", "mistral"]

PROMPT = """\
You are a memory critic for an AI coding assistant.
Analyze this session and extract durable memories worth keeping for future sessions.

MEMORY TYPES:
- user      : operator profile, expertise, preferences — permanent
- feedback  : behavioral rules discovered (corrections or validations) — permanent
- project   : active project state, decisions, deadlines — 90 days TTL
- reference : URLs, file paths, API keys, ports, configs — 180 days TTL

RULES:
- Only include memories with confidence >= 0.70
- Do NOT memorize: code patterns, one-shot fixes, error messages, obvious things
- Do NOT duplicate entries already in MEMORY.md (index provided)
- feedback type: always include **Why:** and **How to apply:** lines
- Keep body under 120 words

SESSION DATA:
{session_data}

EXISTING MEMORY INDEX (avoid duplicates):
{memory_index}

Return ONLY a valid JSON array — no surrounding text:
[
  {{
    "type": "user|feedback|project|reference",
    "name": "Short readable name",
    "description": "One line, max 100 chars — used to decide relevance in future sessions",
    "body": "Full markdown content",
    "confidence": 0.85
  }}
]

If nothing is worth keeping: []
"""


def synthesize(transcript_path: str, memory_dir: Path) -> list:
    """Main entry point. Returns list of {filename, description, type} dicts."""
    try:
        tool_calls, user_messages = _parse_transcript(transcript_path)
        if not tool_calls and not user_messages:
            log.info("Empty transcript — skipping synthesis")
            return []

        session_data = _build_session_data(tool_calls, user_messages)
        mem_index    = _load_index(memory_dir)
        memories     = _call_model(session_data, mem_index)

        created = []
        for mem in memories:
            if mem.get("confidence", 0) < 0.70:
                continue
            result = _write_memory(mem, memory_dir)
            if result:
                created.append(result)
                log.info(f"Written [{result['type']}] {result['filename']}")

        if created:
            _update_index(created, memory_dir)

        return created

    except Exception as e:
        log.error(f"Synthesis error: {e}", exc_info=True)
        return []


def _parse_transcript(transcript_path: str) -> tuple[list, list]:
    """Parse the Claude Code JSONL transcript for tool calls and user messages."""
    tool_calls    = []
    user_messages = []
    try:
        p = Path(transcript_path).expanduser()
        if not p.exists():
            return [], []
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            role = entry.get("role") or entry.get("type", "")

            if role == "user":
                msg = entry.get("message", entry)
                content = msg.get("content", "")
                if isinstance(content, str) and len(content) > 10:
                    user_messages.append(content[:200])
                elif isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            txt = block.get("text", "")
                            if len(txt) > 10:
                                user_messages.append(txt[:200])

            elif role == "assistant":
                msg = entry.get("message", entry)
                content = msg.get("content", [])
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "tool_use":
                            tool_calls.append({
                                "tool":  block.get("name", ""),
                                "input": str(block.get("input", ""))[:150],
                            })
    except Exception as e:
        log.warning(f"Transcript parse error: {e}")
    return tool_calls, user_messages


def _build_session_data(tool_calls: list, user_messages: list) -> str:
    parts = []
    if user_messages:
        parts.append("=== USER MESSAGES ===")
        parts.extend(f"• {m}" for m in user_messages[-20:])
    if tool_calls:
        parts.append("\n=== TOOL CALLS ===")
        for tc in tool_calls[-40:]:
            parts.append(f"• [{tc['tool']}] {tc['input']}")
    return "\n".join(parts)


def _load_index(memory_dir: Path) -> str:
    try:
        idx = memory_dir / "MEMORY.md"
        if idx.exists():
            return "\n".join(idx.read_text(encoding="utf-8").splitlines()[:60])
    except Exception:
        pass
    return ""


def _call_model(session_data: str, memory_index: str) -> list:
    prompt = PROMPT.format(
        session_data=session_data[:5000],
        memory_index=memory_index[:1200],
    )
    if os.environ.get("ANTHROPIC_API_KEY"):
        result = _call_haiku(prompt)
        if result is not None:
            return result
        log.warning("Haiku failed — falling back to Ollama")
    else:
        log.info("No ANTHROPIC_API_KEY — using Ollama")
    return _call_ollama(prompt)


def _call_haiku(prompt: str):
    try:
        import anthropic
        client = anthropic.Anthropic()
        msg    = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = msg.content[0].text.strip() if msg.content else ""
        return _parse_json(raw)
    except Exception as e:
        log.error(f"Haiku error: {e}")
        return None


def _call_ollama(prompt: str) -> list:
    import urllib.request, urllib.error
    url = "http://localhost:11434/api/chat"
    for model in OLLAMA_MODELS:
        try:
            payload = json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {"temperature": 0.2, "num_predict": 2048},
            }).encode()
            req = urllib.request.Request(url, data=payload,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            raw = data.get("message", {}).get("content", "").strip()
            result = _parse_json(raw)
            if result is not None:
                log.info(f"Ollama {model} — {len(result)} memories")
                return result
        except urllib.error.URLError:
            log.warning("Ollama not running (localhost:11434)")
            return []
        except Exception as e:
            log.warning(f"Ollama {model}: {e}")
    return []


def _parse_json(raw: str):
    try:
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.MULTILINE)
        raw = re.sub(r"\s*```\s*$", "", raw, flags=re.MULTILINE)
        m   = re.search(r"(\[.*\])", raw, re.DOTALL)
        raw = m.group(1) if m else raw.strip()
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            parsed = parsed.get("memories", [])
        return [x for x in parsed if isinstance(x, dict) and x.get("type") in MEMORY_SCHEMA]
    except Exception as e:
        log.error(f"JSON parse error: {e}")
        return None


def _write_memory(mem: dict, memory_dir: Path) -> dict | None:
    try:
        memory_dir.mkdir(parents=True, exist_ok=True)
        mem_type = mem.get("type", "project")
        ttl_days = MEMORY_SCHEMA.get(mem_type, {}).get("ttl_days")
        today    = date.today()
        expires  = (today + timedelta(days=ttl_days)).isoformat() if ttl_days else "null"

        name     = mem.get("name", "unnamed")
        desc     = mem.get("description", "")
        body     = mem.get("body", "")
        filename = _to_snake(name) + ".md"
        filepath = memory_dir / filename

        if filepath.exists():
            i = 2
            while filepath.exists():
                filepath = memory_dir / f"{_to_snake(name)}_{i}.md"
                i += 1
            filename = filepath.name

        filepath.write_text(
            f"---\nname: {name}\ndescription: {desc}\ntype: {mem_type}\n"
            f"ttl_days: {ttl_days or 'null'}\ncreated: {today.isoformat()}\n"
            f"expires: {expires}\n---\n\n{body}\n",
            encoding="utf-8",
        )
        return {"filename": filename, "description": desc, "type": mem_type}
    except Exception as e:
        log.error(f"Write memory error: {e}")
        return None


def _to_snake(name: str) -> str:
    s = name.lower()
    for src, dst in [("àâä","a"),("éèêë","e"),("îï","i"),("ôö","o"),("ùûü","u"),("ç","c")]:
        for c in src: s = s.replace(c, dst)
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:60]


def _update_index(created: list, memory_dir: Path):
    from datetime import datetime
    try:
        idx = memory_dir / "MEMORY.md"
        content = idx.read_text(encoding="utf-8") if idx.exists() else "# Memory Index\n"
        ts      = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines   = [f"- [{m['filename']}]({m['filename']}) — {m['description']} _(auto {ts})_"
                   for m in created if m["filename"] not in content]
        if lines:
            marker = "## [AUTO]"
            block  = "\n".join(lines) + "\n"
            if marker in content:
                idx_pos  = content.index(marker) + len(marker)
                content  = content[:idx_pos] + "\n" + block + content[idx_pos:]
            else:
                content  = content.rstrip() + f"\n\n{marker}\n" + block
            idx.write_text(content, encoding="utf-8")
    except Exception as e:
        log.error(f"Index update error: {e}")
