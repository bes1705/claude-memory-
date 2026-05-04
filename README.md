# claude-memory

**Automatic session memory for Claude Code.** No manual saves. No cloud. No subscription.

At the end of every Claude Code session, `claude-memory` automatically captures what happened, synthesizes the durable knowledge, and writes typed memory files — so the next session starts warm.

---

## The problem

Claude Code forgets everything when you close a session. Next session you re-explain your stack, your preferences, your decisions. Every time.

## The solution

`claude-memory` hooks into Claude Code's native Stop event. When your session ends:

1. It reads the session transcript (tool calls + messages)
2. Routes to **Claude Haiku** (fast, cheap) or **Ollama** (local, free) for synthesis
3. Extracts memories typed as `user`, `feedback`, `project`, or `reference`
4. Writes structured `.md` files with TTL expiration
5. Updates `MEMORY.md` — a single index file Claude reads at the next session start

**Zero friction. Zero manual steps.**

---

## Install

```bash
pip install claude-memory

# Add the Stop hook to Claude Code
claude-memory install
```

That's it. The hook is registered. From now on, every session end triggers synthesis.

## Usage

```bash
# Install / check status
claude-memory install

# Remove the hook
claude-memory uninstall
```

## Model options

| Mode | Setup | Cost |
|------|-------|------|
| Cloud (Haiku) | Set `ANTHROPIC_API_KEY` env var | ~$0.001/session |
| Local (Ollama) | Install [Ollama](https://ollama.com) + `ollama pull gemma3` | Free |

If both are available, Haiku is used. If the API key is missing, Ollama is used automatically.

## Memory types

| Type | Content | TTL |
|------|---------|-----|
| `user` | Your role, expertise, preferences | Permanent |
| `feedback` | Behavioral rules (corrections + validations) | Permanent |
| `project` | Active project state, decisions, deadlines | 90 days |
| `reference` | URLs, file paths, API keys, ports | 180 days |

Expired memories are automatically pruned at session end.

## Memory files

Memories are stored in your Claude Code project memory directory:

```
.claude/projects/<project>/memory/
├── MEMORY.md                    ← index (read by Claude at session start)
├── feedback_use_haiku_for_simple_tasks.md
├── project_jarvis_trading_bot.md
└── reference_vps_ssh_config.md
```

Each file has frontmatter:

```markdown
---
name: Use Haiku for simple tasks
description: Route simple queries to Haiku — 10x cheaper
type: feedback
ttl_days: null
created: 2026-05-04
expires: null
---

Always use claude-haiku for tasks under 500 tokens.

**Why:** Cost optimization — Haiku is 10x cheaper than Sonnet for simple lookups.
**How to apply:** Classify task complexity before routing.
```

## Add to CLAUDE.md

To have Claude automatically read memories at session start, add this to your `CLAUDE.md`:

```markdown
## Memory
At session start, read `memory/MEMORY.md` (index).
Load individual memory files only when relevant (lazy loading).
```

## Prior art

This system is protected by two defensive publications establishing prior art:

- **Local-First AI Agent for SMEs** — DOI `10.5281/zenodo.20028737` (2026-05-04)
- **Session-End Memory Synthesis** — DOI `10.5281/zenodo.20029243` (2026-05-04)

The specific combination (stop-hook + tool-call capture + typed schema + TTL + auto-index) is novel as of 2026-05-04.

## Requirements

- Python 3.10+
- Claude Code CLI
- `anthropic` package (optional, for cloud synthesis): `pip install claude-memory[cloud]`
- Ollama (optional, for local synthesis): [ollama.com](https://ollama.com)

## License

MIT — © 2026 seb-stadelmann
