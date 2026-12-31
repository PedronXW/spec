"""AC-001: PipelineService propaga target_files/kind ao PipelineState."""

from fastapi.testclient import TestClient

from app.main import app
from app.services import pipeline as pipeline_module

client = TestClient(app)


def test_pipeline_carries_target_files_and_kind(monkeypatch):
    reg = client.post(
        "/auth/register",
        json={"email": "pipe@acme.com", "password": "Str0ngPass!x", "company_name": "Acme"},
    ).json()
    hdr = {"Authorization": f"Bearer {reg['access_token']}"}
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=hdr,
    ).json()
    demand = client.post(
        "/demands",
        json={
            "title": "t",
            "description": "d",
            "project_id": project["id"],
            "target_files": ["app/x.py"],
            "kind": "docs",
        },
        headers=hdr,
    ).json()

    captured = {}

    class _FakeGraph:
        def invoke(self, initial, config=None):
            captured["initial"] = initial
            return {"status": "created", "classification": {}}

    monkeypatch.setattr(pipeline_module, "build_graph", lambda: _FakeGraph())

    from app.db.uow import UnitOfWork

    with UnitOfWork() as uow:
        pipeline_module.PipelineService().run(demand["id"], uow.db)

    assert captured["initial"].target_files == ["app/x.py"]
    assert captured["initial"].kind == "docs"
