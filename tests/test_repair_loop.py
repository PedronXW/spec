"""F-018: classificador, reparo e bloqueio após 5 tentativas."""

from app.pipeline.nodes import implement as implement_module
from app.pipeline.nodes import test_author as test_author_module
from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState
from app.pipeline.state import TestFile as _TestFile


def _state() -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        implementation={"files": [{"path": "app/x.py", "content": "X = 1\n"}]},
        tests={"files": [{"path": "tests/test_x.py", "content": "def test_x():\n    assert True\n", "ac_id": "1"}]},
        target_files=["app/x.py"],
        kind="code",
        status="tests_authored",
    )


def test_classifier():
    assert module._classify_failure("docker indisponível (fallback)") == "environment"
    assert module._classify_failure("ImportError while importing test") == "tests"
    assert module._classify_failure("sem teste associado") == "tests"
    assert module._classify_failure("assert 1 == 2") == "implementation"
    assert module._classify_failure("build falhou: COPY") == "implementation"
    assert (
        module._classify_failure("assert 'Postgres+pgvector' in content")
        == "implementation"
    )


def test_repairs_tests_then_verified(monkeypatch):
    calls = {"build": 0, "tests": 0}

    def build(_state):
        calls["build"] += 1
        if calls["build"] == 1:
            return [{"ac_id": "1", "status": "fail", "detail": "ImportError while importing test module"}]
        return [{"ac_id": "1", "status": "ok", "detail": "ok"}]

    monkeypatch.setattr(module, "_build_results", build)
    monkeypatch.setattr(module, "_repair_tests", lambda s, e: (calls.__setitem__("tests", calls["tests"] + 1) or s))
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)

    out = module.verify(_state())

    assert out.status == "verified"
    assert calls == {"build": 2, "tests": 1}


def test_repairs_implementation_then_verified(monkeypatch):
    calls = {"build": 0, "impl": 0}

    def build(_state):
        calls["build"] += 1
        if calls["build"] == 1:
            return [{"ac_id": "1", "status": "fail", "detail": "assert 1 == 2"}]
        return [{"ac_id": "1", "status": "ok", "detail": "ok"}]

    monkeypatch.setattr(module, "_build_results", build)
    monkeypatch.setattr(module, "_repair_impl", lambda s, e: (calls.__setitem__("impl", calls["impl"] + 1) or s))
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)

    out = module.verify(_state())

    assert out.status == "verified"
    assert calls == {"build": 2, "impl": 1}


def test_blocks_after_max_attempts(monkeypatch):
    calls = {"build": 0, "repair": 0}

    def build(_state):
        calls["build"] += 1
        return [{"ac_id": "1", "status": "fail", "detail": "ImportError while importing test module"}]

    def repair(s, _e):
        calls["repair"] += 1
        return s

    monkeypatch.setattr(module, "_build_results", build)
    monkeypatch.setattr(module, "_repair_tests", repair)
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)

    out = module.verify(_state())

    assert out.status == "blocked"
    assert "8 tentativas" in out.blocked_reason
    assert calls["build"] == 8
    assert calls["repair"] == 8


def test_environment_blocks_after_one_retry(monkeypatch):
    calls = {"build": 0, "repair": 0}

    def build(_state):
        calls["build"] += 1
        return [{"ac_id": "1", "status": "fail", "detail": "docker indisponível (fallback desabilitado)"}]

    monkeypatch.setattr(module, "_build_results", build)
    monkeypatch.setattr(module, "_repair_tests", lambda s, e: (calls.__setitem__("repair", calls["repair"] + 1) or s))
    monkeypatch.setattr(module, "_repair_impl", lambda s, e: (calls.__setitem__("repair", calls["repair"] + 1) or s))
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)

    out = module.verify(_state())

    assert out.status == "blocked"
    assert calls["build"] == 2
    assert calls["repair"] == 0


class _CaptureLLM:
    def __init__(self):
        self.prompts = []

    def structured_output(self, schema, prompt, **kwargs):
        self.prompts.append(prompt)
        if getattr(schema, "__name__", "") == "Tests":
            return schema(files=[_TestFile(path="tests/test_x.py", content="def test_x():\n    assert True\n", ac_id="1")])
        return schema(files=[{"path": "app/x.py", "content": "X = 2\n"}])


def test_test_author_includes_repair_error(monkeypatch):
    fake = _CaptureLLM()
    monkeypatch.setattr(test_author_module, "LLMService", lambda: fake)
    monkeypatch.setattr(test_author_module, "persist_status", lambda *a, **k: None)
    test_author_module.test_author(_state(), repair_error="boom")
    assert "<erro-anterior>" in fake.prompts[0]
    assert "boom" in fake.prompts[0]


def test_implement_includes_repair_error(monkeypatch):
    fake = _CaptureLLM()
    monkeypatch.setattr(implement_module, "LLMService", lambda: fake)
    monkeypatch.setattr(implement_module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(implement_module, "_repo_url", lambda state: None)
    monkeypatch.setattr(implement_module, "build_repo_context", lambda url: "")
    implement_module.implement(_state(), repair_error="boom")
    assert "<erro-anterior>" in fake.prompts[0]
    assert "boom" in fake.prompts[0]


def test_assertion_summary_extracts_failures():
    detail = "FAILED tests/test_x.py::test_x - AssertionError\nE       assert 1 == 2\nresto"
    summary = module._assertion_summary(detail)
    assert "<assercoes-falhas>" in summary
    assert "assert 1 == 2" in summary
