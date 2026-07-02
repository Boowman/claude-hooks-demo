"""Thin I/O boundary shared by every hook script.

A Claude Code hook receives a JSON payload on stdin and answers back through
its exit code and stdout. Keeping that plumbing in one place lets each hook's
decision logic stay a pure, unit-testable function that never touches stdin or
stdout — the Dependency Rule in miniature: I/O depends on the pure core, never
the other way around.
"""

from __future__ import annotations

import json
import sys
from typing import Any

ALLOW = 0  # let the inspected action proceed
BLOCK = 2  # veto the action; stderr is fed back to the agent


def read_payload() -> dict[str, Any]:
    """Parse the hook payload from stdin.

    Returns an empty dict on malformed input so a hook can never crash the tool
    call it is inspecting — a broken hook should fail open, not take the session
    down with it.
    """
    try:
        return json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return {}


def emit_context(event: str, text: str) -> None:
    """Print a context injection for a SessionStart / PreCompact / prompt hook.

    Claude Code reads the `additionalContext` string and appends it to the
    conversation the agent sees.
    """
    payload = {
        "hookSpecificOutput": {
            "hookEventName": event,
            "additionalContext": text,
        }
    }
    print(json.dumps(payload))


def block(reason: str) -> int:
    """Write a human-readable reason to stderr and return the BLOCK exit code."""
    sys.stderr.write(reason)
    return BLOCK
