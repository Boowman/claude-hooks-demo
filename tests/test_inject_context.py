"""Tests for the inject-context SessionStart / PreCompact hook."""

from inject_context import build_context


def test_includes_branch_and_notes():
    output = build_context("main", "Ship the release")
    assert "main" in output
    assert "Ship the release" in output


def test_handles_missing_notes():
    assert "No project notes found." in build_context("dev", "")
