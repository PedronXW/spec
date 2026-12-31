"""test_author: geração por AC injeta ac_id/case_id e rejeita testes vacuosos."""

from app.pipeline.nodes import test_author as module
from app.pipeline.state import PipelineState


def _state(test_plan=True) -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        plan="plano",
        acceptance_criteria=[
            {"id": "AC-001", "description": "x"},
            {"id": "AC-002", "description": "y"},
        ],
        spec={
            "test_plan": [
                {"id": "TC-1", "ac_id": "AC-001", "level": "unit", "expected_red": "ImportError"},
                {"id": "TC-2", "ac_id": "AC-002", "level": "integration"},
            ]
        }
        if test_plan
        else {},
        status="spec_reviewed",
    )


def _persist(monkeypatch):
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)


def _fake_llm(monkeypatch, handler):
    class Fake:
        def structured_output(self, schema, prompt, **kwargs):
            return handler(schema, prompt)

    monkeypatch.setattr(module, "LLMService", lambda: Fake())


def test_per_ac_drafts_inject_ids(monkeypatch):
    _persist(monkeypatch)
    calls = []

    def handler(schema, prompt):
        calls.append(schema.__name__)
        n = len(calls)
        return schema(
            path=f"tests/test_{n}.py",
            content=f"from app.mod import f\n\ndef test_{n}():\n    assert f() == {n}\n",
        )

    _fake_llm(monkeypatch, handler)

    out = module.test_author(_state())

    files = out.tests["files"]
    assert out.tests["fallback"] is False
    assert [f["ac_id"] for f in files] == ["AC-001", "AC-002"]
    assert files[0]["case_id"] == "TC-1"
    assert files[0]["expected_red"] == "ImportError"
    assert files[1]["level"] == "integration"
    assert calls == ["_TestDraft", "_TestDraft"]


def test_vacuous_draft_falls_back(monkeypatch):
    _persist(monkeypatch)
    _fake_llm(
        monkeypatch,
        lambda schema, prompt: schema(
            path="tests/test_x.py", content="def test_x():\n    assert True\n"
        ),
    )

    out = module.test_author(_state())

    assert out.tests["fallback"] is True
    assert len(out.tests["files"]) == 2


def test_invalid_then_valid_retries_within_ac(monkeypatch):
    _persist(monkeypatch)
    calls = {"n": 0}

    def handler(schema, prompt):
        calls["n"] += 1
        if calls["n"] == 1:
            return schema(path="tests/test_x.py", content="def broken(:\n")
        return schema(
            path="tests/test_x.py",
            content="from app.mod import f\n\ndef test_x():\n    assert f()\n",
        )

    _fake_llm(monkeypatch, handler)

    out = module.test_author(_state())

    assert out.tests["fallback"] is False
    assert calls["n"] == 3


def test_llm_unavailable_falls_back(monkeypatch):
    _persist(monkeypatch)
    from app.repositories.external.llm_client import LLMUnavailableError

    def handler(schema, prompt):
        raise LLMUnavailableError("fora")

    _fake_llm(monkeypatch, handler)

    out = module.test_author(_state())

    assert out.tests["fallback"] is True


def test_file_read_test_is_not_vacuous():
    content = (
        "import os\n\ndef test_x():\n"
        "    assert os.path.exists('app/x.py')\n"
    )
    assert module._is_vacuous(content) is False


def test_draft_problem_rejects_outside_targets():
    content = "def test_x():\n    content = open('docs/other.md').read()\n    assert content\n"
    problem = module._draft_problem(content, "tests/test_x.py", {"docs/README.md"})
    assert "fora dos alvos" in problem


def test_draft_problem_accepts_allowed_target():
    content = "def test_x():\n    content = open('docs/README.md').read()\n    assert content\n"
    problem = module._draft_problem(content, "tests/test_x.py", {"docs/README.md"})
    assert problem == ""


def test_duplicate_draft_paths_are_made_unique(monkeypatch):
    _persist(monkeypatch)
    calls = {"n": 0}

    def handler(schema, prompt):
        calls["n"] += 1
        n = calls["n"]
        return schema(
            path="tests/test_docs.py",
            content=f"def test_{n}():\n    assert {n} == {n}\n",
        )

    _fake_llm(monkeypatch, handler)

    out = module.test_author(_state())

    paths = [f["path"] for f in out.tests["files"]]
    assert len(paths) == 2
    assert len(set(paths)) == 2


def test_draft_problem_rejects_arrow_notation():
    content = (
        "def test_x():\n"
        "    content = open('ARCHITECTURE.md').read()\n"
        "    assert 'Controller->Service->Repository' in content\n"
    )
    problem = module._draft_problem(content, "tests/test_x.py", {"ARCHITECTURE.md"})
    assert "->" in problem


def test_draft_problem_rejects_long_literal():
    content = (
        "def test_x():\n"
        "    assert 'palavra ' * 6 == 'palavra palavra palavra palavra palavra palavra '\n"
    )
    problem = module._draft_problem(content, "tests/test_x.py", set())
    assert "longa" in problem


def test_draft_problem_requires_case_insensitive_doc_compare():
    content = (
        "def test_x():\n"
        "    content = open('docs/README.md').read()\n"
        "    assert 'mapa' in content\n"
    )
    problem = module._draft_problem(content, "tests/test_x.py", {"docs/README.md"})
    assert "lower" in problem


def test_draft_problem_rejects_mutating_tests():
    content = (
        "import os\n\ndef test_x():\n"
        "    os.remove('app/__init__.py')\n"
        "    assert not os.path.exists('app/__init__.py')\n"
    )
    problem = module._draft_problem(content, "tests/test_x.py", {"app/__init__.py"})
    assert "somente leitura" in problem


def test_mutating_draft_uses_safe_readonly_fallback(monkeypatch):
    _persist(monkeypatch)
    state = _state()
    state.target_files = ["app/__init__.py"]
    state.acceptance_criteria = [{"id": "AC-001", "files": ["app/__init__.py"]}]
    state.spec = {"test_plan": [{"id": "TC-1", "ac_id": "AC-001"}]}
    _fake_llm(
        monkeypatch,
        lambda schema, prompt: schema(
            path="tests/test_x.py",
            content=(
                "import os\n\ndef test_x():\n"
                "    os.remove('app/__init__.py')\n"
                "    assert not os.path.exists('app/__init__.py')\n"
            ),
        ),
    )

    out = module.test_author(state)

    assert out.tests["fallback"] is False
    assert "open('app/__init__.py')" in out.tests["files"][0]["content"]
    assert "os.remove" not in out.tests["files"][0]["content"]


def test_safe_fallback_imports_regular_python_targets():
    state = _state()
    state.target_files = ["app/models.py"]
    ac = {"id": "AC-001", "files": ["app/models.py"]}

    fallback = module._safe_fallback_for_ac(state, ac)

    assert fallback is not None
    assert "import app.models as mod_0" in fallback["content"]
    assert "assert mod_0 is not None" in fallback["content"]


def test_draft_problem_rejects_symbol_combined_literal():
    content = (
        "def test_x():\n"
        "    content = open('ARCHITECTURE.md').read().lower()\n"
        "    assert 'postgres+pgvector' in content\n"
    )
    problem = module._draft_problem(content, "tests/test_x.py", {"ARCHITECTURE.md"})
    assert "separadamente" in problem


def test_draft_problem_requires_target_import():
    literal = (
        "def test_x():\n"
        "    content = open('app/models.py').read()\n"
        "    assert content\n"
    )
    problem = module._draft_problem(
        literal, "tests/test_x.py", {"app/models.py"}, {"app.models"}
    )
    assert "importar" in problem

    imported = "from app.models import Document\n\ndef test_x():\n    assert Document\n"
    assert (
        module._draft_problem(
            imported, "tests/test_x.py", {"app/models.py"}, {"app.models"}
        )
        == ""
    )


def test_draft_problem_rejects_external_tools():
    content = (
        "import subprocess\n\ndef test_x():\n"
        "    assert subprocess.run(['true']).returncode == 0\n"
    )
    problem = module._draft_problem(content, "tests/test_x.py", set())
    assert "externas" in problem


def test_draft_problem_rejects_env_values():
    content = (
        "def test_x():\n"
        "    content = open('.env.example').read()\n"
        "    assert 'API_KEY=abc' in content\n"
    )
    problem = module._draft_problem(content, "tests/test_x.py", {".env.example"})
    assert "key names" in problem


def test_draft_problem_rejects_invented_headings():
    content = (
        "def test_x():\n"
        "    content = open('docs/README.md').read().lower()\n"
        "    assert '## contributing guidelines' in content\n"
    )
    problem = module._draft_problem(
        content, "tests/test_x.py", {"docs/README.md"}, None, "critério de aceite em português"
    )
    assert "do not invent sections" in problem


def test_draft_problem_rejects_fixtures_and_mocks():
    content = (
        "import pytest\n\n@pytest.fixture\ndef read_file():\n    return 'x'\n\n"
        "def test_x(read_file):\n    assert read_file()\n"
    )
    problem = module._draft_problem(content, "tests/test_x.py", set())
    assert "fixtures/mocks" in problem


def test_draft_problem_rejects_magic_numbers():
    content = (
        "def test_x():\n"
        "    chunks = [1, 2, 3]\n"
        "    assert len(chunks) == 23\n"
    )
    problem = module._draft_problem(
        content, "tests/test_x.py", set(), None, "critério", ""
    )
    assert "magic number 23" in problem

    allowed_problem = module._draft_problem(
        content, "tests/test_x.py", set(), None, "critério", '{"expected": 23}'
    )
    assert "magic number" not in allowed_problem


def test_test_kind_is_propagated(monkeypatch):
    _persist(monkeypatch)
    state = _state()
    state.spec["test_plan"] = [
        {"id": "TC-1", "ac_id": "AC-001", "test_kind": "structural"},
        {"id": "TC-2", "ac_id": "AC-002", "test_kind": "behavioral"},
    ]
    _fake_llm(
        monkeypatch,
        lambda schema, prompt: schema(
            path="tests/test_x.py",
            content="def test_x():\n    assert 1 == 1\n",
        ),
    )

    out = module.test_author(state)

    kinds = [f["test_kind"] for f in out.tests["files"]]
    assert kinds == ["structural", "behavioral"]


def test_draft_problem_rejects_unknown_fixtures():
    content = "def test_x(read_file):\n    assert read_file\n"
    problem = module._draft_problem(content, "tests/test_x.py", set())
    assert "unknown fixtures" in problem

    partial = (
        "import pytest\n\n"
        "@pytest.mark.parametrize('section', ['a'])\n"
        "def test_x(file, section):\n    assert section\n"
    )
    assert "unknown fixtures" in module._draft_problem(
        partial, "tests/test_x.py", set()
    )


def test_draft_problem_rejects_invented_tool_sections():
    content = (
        "def test_x():\n"
        "    content = open('pyproject.toml').read().lower()\n"
        "    assert '[tool.poetry]' in content\n"
    )
    problem = module._draft_problem(
        content, "tests/test_x.py", {"pyproject.toml"}, None, "pyproject toml valid", ""
    )
    assert "config sections" in problem


def test_draft_problem_rejects_literal_outside_spec():
    content = (
        "def test_x():\n"
        "    content = open('ARCHITECTURE.md').read().lower()\n"
        "    assert 'data_flow' in content\n"
    )
    problem = module._draft_problem(
        content, "tests/test_x.py", {"ARCHITECTURE.md"}, None, "architecture data flow", ""
    )
    assert "not in the acceptance criteria" in problem


def test_legacy_without_test_plan_uses_tests_schema(monkeypatch):
    _persist(monkeypatch)
    calls = []

    def handler(schema, prompt):
        calls.append(schema.__name__)
        return schema(
            files=[
                {
                    "path": "tests/test_a.py",
                    "content": "def test_a():\n    assert 1 == 1\n",
                    "ac_id": "AC-001",
                }
            ]
        )

    _fake_llm(monkeypatch, handler)

    out = module.test_author(_state(test_plan=False))

    assert calls == ["Tests"]
    assert out.tests["fallback"] is False
