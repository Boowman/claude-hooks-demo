#!/usr/bin/env python3
"""UserPromptSubmit hook — inspect each prompt and flag leaked secrets.

Runs before the agent sees the prompt. When the prompt looks like it contains a
credential, it injects a short warning so the agent knows not to echo, store, or
commit it. This demonstrates read-only prompt inspection: it annotates, it never
blocks.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass

from _shared import emit_context, read_payload


@dataclass(frozen=True)
class Annotation:
    note: str


# (pattern, what it looks like). Searched against the submitted prompt.
SECRET_PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9]{16,}"), "an API key"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "an AWS access key"),
    (re.compile(r"ghp_[A-Za-z0-9]{20,}"), "a GitHub token"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "a private key"),
]


def scan(prompt: str) -> Annotation:
    """Pure inspection: build a context note for a submitted prompt."""
    for pattern, kind in SECRET_PATTERNS:
        if pattern.search(prompt):
            return Annotation(
                f"Note: the submitted prompt appears to contain {kind}. "
                "Do not echo it back, store it, or commit it."
            )
    return Annotation("")


def main() -> int:
    payload = read_payload()
    annotation = scan(payload.get("prompt", ""))

    if annotation.note:
        emit_context("UserPromptSubmit", annotation.note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
