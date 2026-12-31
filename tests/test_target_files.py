"""AC-001/002/003: target_files/kind, escopo e retry focado."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.pipeline.nodes import implement as module
from app.pipeline.state import Implementation, PipelineState
from app.repositories.external.llm_client import LLMUnavailableError

client = TestClient(app)


def _auth(email="tf@acme.com") -> tuple[dict, dict]:
    reg = client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": "Acme"},
    ).json()
    return reg, {"Authorization": f"Bearer {reg['access_token']}"}


def _project(hdr: dict) -> dict:
    return client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=hdr,
    ).json()


def test_demand_create_target_files():
    reg, hdr = _auth()
    project = _project(hdr)

    resp = client.post(
        "/demands",
        json={
            "title": "t",
            "description": "d",
            "project_id": project["id"],
            "target_files": ["app/x.py"],
            "kind": "infra",
        },
        headers=hdr,
    )

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["target_files"] == ["app/x.py"]
    assert data["kind"] == "infra"
    got = client.get(f"/demands/{data['id']}", headers=hdr).json()
    assert got["target_files"] == ["app/x.py"]
    assert got["kind"] == "infra"


@pytest.mark.parametrize(
    "bad",
    ["../etc/passwd", "/etc/passwd", "app/../../etc/passwd", "", "app/../x.py"],
)
def test_demand_rejects_invalid_target_files(bad):
    _reg, hdr = _auth("tfp@acme.com")
    project = _project(hdr)
    resp = client.post(
        "/demands",
        json={
            "title": "t",
            "description": "d",
            "project_id": project["id"],
            "target_files": [bad],
            "kind": "code",
        },
        headers=hdr,
    )
    assert resp.status_code == 422


def test_demand_rejects_invalid_kind():
    _reg, hdr = _auth("tfk@acme.com")
    project = _project(hdr)
    resp = client.post(
        "/demands",
        json={
            "title": "t",
            "description": "d",
            "project_id": project["id"],
            "target_files": ["app/x.py"],
            "kind": "other",
        },
        headers=hdr,
    )
    assert resp.status_code == 422


def test_parse_filters_and_dedupes():
    result = Implementation(
        files=[
            {"path": "app/x.py", "content": "X = 1\n"},
            {"path": "app/y.py", "content": "Y = 1\n"},
            {"path": "app/x.py", "content": "X = 2\n"},
        ]
    )
    files = module._parse_implementation(result, "Rewrite app/y.py", ["app/x.py"])
    assert len(files) == 1
    assert files[0]["content"] == "X = 2\n"


def _state() -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        plan="p",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        knowledge={},
        target_files=["app/a.py", "app/b.py"],
        kind="code",
        status="analyzed",
    )


def test_missing_target_files_triggers_retry(monkeypatch):
    class FakeLLM:
        def __init__(self):
            self.calls = []

        def structured_output(self, schema, prompt, **kwargs):
            self.calls.append(prompt)
            if len(self.calls) == 1:
                return Implementation(files=[{"path": "app/a.py", "content": "A = 1\n"}])
            return Implementation(files=[{"path": "app/b.py", "content": "B = 1\n"}])

    fake = FakeLLM()
    monkeypatch.setattr(module, "LLMService", lambda: fake)
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(module, "build_repo_context", lambda url: "")

    out = module.implement(_state())

    paths = {f["path"] for f in out.implementation["files"]}
    assert paths == {"app/a.py", "app/b.py"}
    assert len(fake.calls) == 2
    assert "<tipo>" in fake.calls[0]
    assert "<arquivos-alvo>" in fake.calls[0]
    assert fake.calls[1].startswith("A resposta anterior")
    assert "app/b.py" in fake.calls[1]


def test_retry_failure_keeps_first_files(monkeypatch):
    class FakeLLM:
        def __init__(self):
            self.calls = 0

        def structured_output(self, schema, prompt, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return Implementation(files=[{"path": "app/a.py", "content": "A = 1\n"}])
            raise LLMUnavailableError("boom")

    fake = FakeLLM()
    monkeypatch.setattr(module, "LLMService", lambda: fake)
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(module, "build_repo_context", lambda url: "")

    out = module.implement(_state())

    assert {f["path"] for f in out.implementation["files"]} == {"app/a.py"}


def test_retry_overwrites_and_drops_out_of_scope(monkeypatch):
    class FakeLLM:
        def __init__(self):
            self.calls = 0

        def structured_output(self, schema, prompt, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return Implementation(files=[{"path": "app/a.py", "content": "A1\n"}])
            return Implementation(
                files=[
                    {"path": "app/a.py", "content": "A2\n"},
                    {"path": "app/evil.py", "content": "E\n"},
                ]
            )

    fake = FakeLLM()
    monkeypatch.setattr(module, "LLMService", lambda: fake)
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(module, "build_repo_context", lambda url: "")

    out = module.implement(_state())

    files = {f["path"]: f["content"] for f in out.implementation["files"]}
    assert files["app/a.py"] == "A2\n"
    assert "app/evil.py" not in files
