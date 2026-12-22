"""AC-004: validação estática de Python/TOML/YAML/Dockerfile."""

from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState


def test_invalid_files_are_reported():
    files = [
        {"path": "bad.py", "content": "def x(:\n"},
        {"path": "pyproject.toml", "content": "[project\n"},
        {"path": "docker-compose.yaml", "content": "services: [\n"},
        {"path": "Dockerfile", "content": "RUN echo hi\n"},
    ]

    errors = module._validation_errors(files)

    assert len(errors) == 4
    for path in ("bad.py", "pyproject.toml", "docker-compose.yaml", "Dockerfile"):
        assert any(error.startswith(path) for error in errors), path


def test_valid_files_pass():
    files = [
        {"path": "x.py", "content": "X = 1\n"},
        {"path": "pyproject.toml", "content": "[project]\nname = 'x'\n"},
        {"path": "docker-compose.yml", "content": "services: {}\n"},
        {"path": "docker/Dockerfile", "content": "FROM python:3.12-slim\n"},
    ]

    assert module._validation_errors(files) == []


def test_invalid_toml_blocks_demand(monkeypatch):
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    state = PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        implementation={"files": [{"path": "pyproject.toml", "content": "[project\n"}]},
        tests={
            "files": [
                {
                    "path": "tests/test_x.py",
                    "content": "def test_x():\n    assert True\n",
                    "ac_id": "1",
                }
            ]
        },
        status="tests_authored",
    )

    results = module._build_results(state)

    assert results[0]["status"] == "fail"
    assert "implementação inválida" in results[0]["detail"]
