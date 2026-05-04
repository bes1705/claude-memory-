# -*- coding: utf-8 -*-
"""claude-memory — Installer. Adds the Stop hook to Claude Code settings."""
import sys, json, shutil
from pathlib import Path


SETTINGS_PATHS = [
    Path.home() / ".claude" / "settings.json",
    Path.home() / ".config" / "claude" / "settings.json",
]
HOOK_CMD = f"{sys.executable} -m claude_memory.hook"


def install():
    settings_path = _find_settings()
    if not settings_path:
        print("Claude Code settings.json not found.")
        print("Create it manually at ~/.claude/settings.json")
        return False

    try:
        content = settings_path.read_text(encoding="utf-8") if settings_path.exists() else "{}"
        settings = json.loads(content)
    except json.JSONDecodeError:
        settings = {}

    settings.setdefault("hooks", {}).setdefault("Stop", [])
    existing = [h for block in settings["hooks"]["Stop"]
                for h in block.get("hooks", [])
                if "claude_memory" in h.get("command", "")]

    if existing:
        print("claude-memory hook already installed.")
        return True

    settings["hooks"]["Stop"].append({
        "matcher": ".*",
        "hooks": [{"type": "command", "command": HOOK_CMD}]
    })

    backup = settings_path.with_suffix(".json.bak")
    if settings_path.exists():
        shutil.copy(settings_path, backup)
        print(f"Backup: {backup}")

    settings_path.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Installed hook in {settings_path}")
    print("claude-memory will synthesize memories at the end of each Claude Code session.")
    return True


def uninstall():
    settings_path = _find_settings()
    if not settings_path or not settings_path.exists():
        print("Settings not found.")
        return

    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    stop_hooks = settings.get("hooks", {}).get("Stop", [])
    new_hooks  = [b for b in stop_hooks
                  if not any("claude_memory" in h.get("command", "")
                             for h in b.get("hooks", []))]
    settings["hooks"]["Stop"] = new_hooks
    settings_path.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
    print("claude-memory hook removed.")


def _find_settings():
    for p in SETTINGS_PATHS:
        if p.exists():
            return p
    return SETTINGS_PATHS[0]


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "install"
    if cmd == "uninstall":
        uninstall()
    else:
        install()


if __name__ == "__main__":
    main()
