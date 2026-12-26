"""F-044: assist mode e tool factory."""

import pytest

from app.architect.assist import AssistError, assist, suggest_tools
from app.architect.factory import FactoryError, build_manifest


def test_suggest_tools():
    assert suggest_tools([{"path": "docs/README.md"}]) == ["docs"]
    assert suggest_tools([{"path": "app/x.py"}]) == ["review", "tests"]
    assert suggest_tools([{"path": "app/x.py"}, {"path": "docs/a.md"}]) == ["docs", "review", "tests"]


def test_assist():
    result = assist([{"path": "app/x.py", "content": "X = 1\n"}])
    assert result.verdict.status == "approved"
    assert result.suggested_tools == ["review", "tests"]

    blocked = assist([{"path": "app/x.py", "content": "def broken(:\n"}])
    assert blocked.verdict.status == "changes_required"

    with pytest.raises(AssistError):
        assist([])


def test_factory():
    docs = build_manifest("docs", "docs-tool")
    assert docs.name == "docs-tool"
    assert docs.version == "1.0.0"
    assert docs.entrypoint
    tests = build_manifest("tests", "tests-tool")
    assert tests.name == "tests-tool"
    with pytest.raises(FactoryError):
        build_manifest("unknown", "x")
