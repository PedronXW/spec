"""Test_author: testes inválidos caem no fallback determinístico por AC."""

from app.pipeline.nodes import test_author as module
from app.pipeline.state import PipelineState
from app.pipeline.state import TestFile as _TestFile
from app.pipeline.state import Tests as _Tests


class _FakeLLM:
    def structured_output(self, _schema, _prompt, **kwargs):
        return _Tests(
            files=[_TestFile(path="tests/test_1.py", content="def broken(:\n", ac_id="1")]
        )


class _NoTestFunctionLLM:
    def structured_output(self, _schema, _prompt, **kwargs):
        return _Tests(
            files=[_TestFile(path="tests/test_1.py", content="assert 1 == 1\n", ac_id="1")]
        )


class _ValidLLM:
    def structured_output(self, _schema, _prompt, **kwargs):
        return _Tests(
            files=[
                _TestFile(
                    path="tests/test_1.py",
                    content="def test_1():\n    assert True\n",
                    ac_id="1",
                )
            ]
        )


def test_invalid_generated_test_falls_back(monkeypatch):
    monkeypatch.setattr(module, "LLMService", lambda: _FakeLLM())
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    state = PipelineState(
        demand_id="d1",
        project_id="p1",
        company_id="c1",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        status="implemented",
    )
    out = module.test_author(state)
    files = out.tests["files"]
    assert files
    assert out.tests["fallback"] is True
    assert all(f["ac_id"] == "1" for f in files)
    for f in files:
        compile(f["content"], "<test>", "exec")


def test_test_file_without_test_function_falls_back(monkeypatch):
    monkeypatch.setattr(module, "LLMService", lambda: _NoTestFunctionLLM())
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    state = PipelineState(
        demand_id="d1",
        project_id="p1",
        company_id="c1",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        status="implemented",
    )
    files = module.test_author(state).tests["files"]
    assert files
    assert all("def test_" in f["content"] or "unittest" in f["content"] for f in files)


def test_valid_generated_test_is_not_fallback(monkeypatch):
    monkeypatch.setattr(module, "LLMService", lambda: _ValidLLM())
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    state = PipelineState(
        demand_id="d1",
        project_id="p1",
        company_id="c1",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        status="implemented",
    )
    out = module.test_author(state)
    assert out.tests["fallback"] is False
