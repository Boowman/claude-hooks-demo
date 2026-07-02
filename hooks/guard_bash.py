#!/usr/bin/env python3
"""PreToolUse hook — veto dangerous shell commands before Bash runs them.

Bound to the Bash tool in ``.claude/settings.json``. It reads the pending
command from the payload, checks it against a small deny-list of unambiguously
destructive shapes, and exits 2 to block the call on a match. The rules are
deliberately conservative so the hook stays out of the way of ordinary work.

Exit codes:
  0  allow the command
  2  block the command (stderr is shown to the agent)
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass

from _shared import ALLOW, block, read_payload


@dataclass(frozen=True)
class Verdict:
    allowed: bool
    reason: str = ""


# (pattern, human explanation), most severe first. Patterns are searched
# against the raw command string.
DENY_RULES = [
    (re.compile(r"\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r"),
     "a recursive force-delete (rm -rf)"),
    (re.compile(r":\s*\(\s*\)\s*\{.*:\s*\|\s*:.*&\s*\}\s*;"),
     "a fork bomb"),
    (re.compile(r"\bmkfs\.\w+"),
     "a filesystem format (mkfs)"),
    (re.compile(r"\bdd\b.*\bof=/dev/"),
     "a raw write to a device (dd of=/dev/…)"),
    (re.compile(r">\s*/dev/sd[a-z]"),
     "a redirect over a raw disk"),
    (re.compile(r"\bgit\s+push\b.*--force(?!-with-lease)"),
     "a force-push (use --force-with-lease)"),
]


def evaluate(command: str) -> Verdict:
    """Pure policy: decide whether a shell command is safe to run."""
    for pattern, why in DENY_RULES:
        if pattern.search(command):
            return Verdict(False, why)
    return Verdict(True)


def main() -> int:
    payload = read_payload()

    if payload.get("tool_name") != "Bash":
        return ALLOW

    command = payload.get("tool_input", {}).get("command", "")
    verdict = evaluate(command)

    if verdict.allowed:
        return ALLOW

    return block(
        "Blocked by guard-bash hook.\n\n"
        f"Refusing to run: {command}\n"
        f"Reason: this looks like {verdict.reason}.\n"
        "If it is genuinely intended, run it yourself outside the agent.\n"
    )


if __name__ == "__main__":
    sys.exit(main())
