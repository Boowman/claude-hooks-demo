"""Tests for the tag-prompt UserPromptSubmit hook."""

from tag_prompt import scan


def test_flags_api_key():
    assert scan("my key is sk-ABCDEF0123456789ghij").note


def test_flags_github_token():
    assert scan("token ghp_ABCDEFGHIJ0123456789KL").note


def test_clean_prompt_has_no_note():
    assert scan("please refactor the parser").note == ""
