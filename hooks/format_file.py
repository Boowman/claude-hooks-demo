#!/usr/bin/env python3
"""PostToolUse hook — format a file right after the agent edits it.

Bound to ``Edit|Write`` in ``.claude/settings.json``. It looks up a formatter
for the edited file's extension and runs it only if that formatter is installed.
A missing formatter is skipped silently: the edit already succeeded, so the hook
must never turn a good edit into a failure.

Exit code is always 0 — formatting is best-effort, not a gate.
"""

from __future__ import annotations

import shutil
import subprocess
import sys

from _shared import ALLOW, read_payload

# file extension → formatter argv. The edited path is appended at call time.
FORMATTERS = {
    ".py": ["ruff", "format"],
    ".js": ["prettier", "--write"],
    ".jsx": ["prettier", "--write"],
    ".ts": ["prettier", "--write"],
    ".tsx": ["prettier", "--write"],
    ".json": ["prettier", "--write"],
    ".md": ["prettier", "--write"],
}


def formatter_for(path: str) -> list[str] | None:
    """Pure lookup: the formatter argv for a path, or None if unhandled."""
    for extension, argv in FORMATTERS.items():
        if path.endswith(extension):
            return argv
    return None


def main() -> int:
    payload = read_payload()
    path = payload.get("tool_input", {}).get("file_path", "")

    argv = formatter_for(path)
    if argv is None or shutil.which(argv[0]) is None:
        return ALLOW

    subprocess.run([*argv, path], capture_output=True)
    return ALLOW


if __name__ == "__main__":
    sys.exit(main())
