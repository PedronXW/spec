"""F-039: gerador de testes estruturais."""

import pytest

from app.architect.tools.tests import ToolError, generate_file_test, generate_sections_test


def test_generate_file_test():
    first = generate_file_test("docs/README.md", "AC-001")
    second = generate_file_test("docs/README.md", "AC-001")
    assert first == second
    assert first["ac_id"] == "AC-001"
    assert first["path"].startswith("tests/test_")
    assert "read_text" in first["content"]
    assert "assert" in first["content"]
    assert "assert True" not in first["content"]


def test_generate_sections_test():
    out = generate_sections_test("docs/README.md", ["Usage", "License"], "AC-002")
    assert out["ac_id"] == "AC-002"
    assert "## usage" in out["content"].lower()
    assert "## license" in out["content"].lower()
    assert "lower()" in out["content"]


def test_invalid_inputs():
    with pytest.raises(ToolError):
        generate_file_test("")
    with pytest.raises(ToolError):
        generate_sections_test("docs/README.md", [])
