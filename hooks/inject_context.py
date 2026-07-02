#!/usr/bin/env python3
"""SessionStart + PreCompact hook — inject fresh project context.

Gives the agent a small orientation at the start of every session and again
before a compaction (which would otherwise drop it): the current git branch and
whatever notes live in ``.claude-context.md``. Bound to both events in
``.claude/settings.json`` so the context is restored, not just set once.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from _shared import emit_context, read_payload

ROOT = Path(__file__).resolve().parents[1]
NOTES = ROOT / ".claude-context.md"
GIT_TIMEOUT_SECONDS = 5


def current_branch() -> str:
    """Read the checked-out branch, or 'unknown' if git is unavailable."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return result.stdout.strip() or "unknown"


def build_context(branch: str, notes: str) -> str:
    """Pure assembly of the injected context block."""
    body = notes.strip() or "No project notes found."
    return (
        "Project context (injected by the inject-context hook)\n\n"
        f"Git branch: {branch}\n\n"
        f"{body}\n"
    )


def main() -> int:
    payload = read_payload()
    event = payload.get("hook_event_name", "SessionStart")
    notes = NOTES.read_text() if NOTES.exists() else ""

    emit_context(event, build_context(current_branch(), notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
