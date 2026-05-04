# claude-memory

[![CI](https://github.com/bes1705/claude-memory/actions/workflows/ci.yml/badge.svg)](https://github.com/bes1705/claude-memory/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/claude-memory)](https://pypi.org/project/claude-memory/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Automatic session memory for Claude Code. Local-first, typed schema, zero cloud required.**

---

## Why this, when claude-mem already exists?

`claude-mem` is cloud-only — it requires an Anthropic API key, costs money per session, and sends your session data to an external API.

`claude-memory` does the same thing but works entirely offline via [Ollama](https://ollama.com) and is **free by default**. Cloud (Haiku) is optional when you need higher quality.

The second difference is structure. Most memory tools write a monolithic markdown blob. `claude-memory` writes **typed files with TTL expiration** and a single `MEMORY.md` index — so Claude loads only what's relevant, and stale data prunes itself automatically.

| | claude-mem | **claude-memory** |
|---|---|---|
| Works offline | ✗ | **✓ (Ollama)** |
| Typed schema | ✗ | **✓ (user/feedback/project/reference)** |
| TTL expiration | ✗ | **✓ (auto-pruning)** |
| Per-file frontmatter | ✗ | **✓** |
| Cost | API required | **Free (Ollama) or ~$0.001/session (Haiku)** |

---

## How it works

`claude-memory` hooks into Claude Code's native Stop event. When your session ends:

1. Reads the session transcript (tool calls + messages)
2. Routes to **Ollama** (local, free) or **Claude Haiku** (fast, cheap) for synthesis
3. Extracts memories typed as `user`, `feedback`, `project`, or `reference`
4. Writes structured `.md` files with TTL expiration
5. Updates `MEMORY.md` — a single index Claude reads at the next session start

**Zero friction. Zero manual steps.**

---

## Install

```bash
pip install claude-memory

# Add the Stop hook to Claude Code
claude-memory install
```

That's it. The hook is registered. Every session end triggers synthesis automatically.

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
| Local (Ollama) | Install [Ollama](https://ollama.com) + `ollama pull gemma3` | **Free** |
| Cloud (Haiku) | Set `ANTHROPIC_API_KEY` env var | ~$0.001/session |

Ollama is the default. If Ollama is unavailable and `ANTHROPIC_API_KEY` is set, Haiku is used as fallback.

## Memory types

| Type | Content | TTL |
|------|---------|-----|
| `user` | Your role, expertise, preferences | Permanent |
| `feedback` | Behavioral rules (corrections + validations) | Permanent |
| `project` | Active project state, decisions, deadlines | 90 days |
| `reference` | URLs, file paths, API keys, ports | 180 days |

Expired memories are automatically pruned at session end.

## Memory structure

Memories are stored in your Claude Code project memory directory:

```
.claude/projects/<project>/memory/
├── MEMORY.md                    ← index (read by Claude at session start)
├── feedback_use_haiku_for_simple_tasks.md
├── project_jarvis_trading_bot.md
└── reference_vps_ssh_config.md
```

Each file uses frontmatter:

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
- Ollama (recommended, free): [ollama.com](https://ollama.com) + `ollama pull gemma3`
- `anthropic` package (optional, for cloud fallback): `pip install claude-memory[cloud]`

## License

MIT — © 2026 seb-stadelmann
