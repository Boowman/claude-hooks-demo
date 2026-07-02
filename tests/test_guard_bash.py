"""Tests for the guard-bash PreToolUse hook."""

import json
import subprocess
import sys
from pathlib import Path

from guard_bash import evaluate

HOOK = Path(__file__).resolve().parents[1] / "hooks" / "guard_bash.py"


def run_hook(payload: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
    )


def test_allows_ordinary_commands():
    assert evaluate("ls -la").allowed
    assert evaluate("git status").allowed
    assert evaluate("rm build/output.txt").allowed


def test_blocks_recursive_force_delete():
    verdict = evaluate("rm -rf /")
    assert not verdict.allowed
    assert "delete" in verdict.reason


def test_blocks_fork_bomb():
    assert not evaluate(":(){ :|:& };:").allowed


def test_blocks_force_push_but_allows_force_with_lease():
    assert not evaluate("git push --force origin main").allowed
    assert evaluate("git push --force-with-lease origin main").allowed


def test_blocked_command_exits_with_code_2():
    result = run_hook({"tool_name": "Bash", "tool_input": {"command": "rm -rf /"}})
    assert result.returncode == 2
    assert "Blocked" in result.stderr


def test_non_bash_tool_is_ignored():
    result = run_hook({"tool_name": "Read", "tool_input": {}})
    assert result.returncode == 0
