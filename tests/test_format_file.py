"""Tests for the format-file PostToolUse hook."""

from format_file import formatter_for


def test_maps_python_to_ruff():
    assert formatter_for("packages/app/main.py") == ["ruff", "format"]


def test_maps_typescript_to_prettier():
    assert formatter_for("src/index.ts") == ["prettier", "--write"]


def test_unknown_extension_returns_none():
    assert formatter_for("notes.txt") is None
    assert formatter_for("Makefile") is None
