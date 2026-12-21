"""Sanitização de conteúdo do LLM (cercas markdown)."""

from app.pipeline.sanitize import strip_code_fences


def test_strip_fences_with_language():
    raw = "```python\nprint('ok')\n```"
    assert strip_code_fences(raw) == "print('ok')\n"


def test_strip_fences_without_language():
    raw = "```\ndef x():\n    return 1\n```"
    assert strip_code_fences(raw) == "def x():\n    return 1\n"


def test_plain_content_unchanged():
    assert strip_code_fences("VERSION = '1'\n") == "VERSION = '1'\n"


def test_empty_content():
    assert strip_code_fences("   ") == ""
