"""Gate opcional de aprovação humana da spec (default OFF)."""

from fastapi.testclient import TestClient

from app.main import app
from app.pipeline.nodes import analyze as analyze_module
from app.pipeline.nodes import spec_review as spec_review_module
from app.pipeline.state import PipelineState

client = TestClient(app)


def _state(**overrides) -> PipelineState:
    data = {
        "demand_id": "d",
        "project_id": "p",
        "company_id": "c",
        "title": "t",
        "description": "d",
        "acceptance_criteria": [{"id": "AC-001", "description": "x"}],
        "status": "knowledge_ready",
    }
    data.update(overrides)
    return PipelineState(**data)


def test_analyze_waits_for_approval_when_required(monkeypatch):
    monkeypatch.setattr(analyze_module, "persist_status", lambda *a, **k: None)

    out = analyze_module.analyze(
        _state(knowledge={"require_spec_approval": True})
    )

    assert out.status == "spec_ready"
    assert out.spec.get("plan")
    assert out.acceptance_criteria


def test_analyze_skips_llm_when_spec_approved(monkeypatch):
    monkeypatch.setattr(analyze_module, "persist_status", lambda *a, **k: None)

    def forbidden(*args, **kwargs):
        raise AssertionError("LLM não deveria ser chamado com spec aprovada")

    monkeypatch.setattr(analyze_module, "LLMService", forbidden)

    state = _state(
        spec_approved=True,
        plan="plano aprovado",
        spec={"plan": "plano aprovado", "acceptance_criteria": [{"id": "AC-001"}]},
        status="queued",
    )
    out = analyze_module.analyze(state)

    assert out.status == "analyzed"
    assert out.plan == "plano aprovado"


def test_spec_review_skips_approved_spec(monkeypatch):
    monkeypatch.setattr(
        spec_review_module,
        "_review_spec",
        lambda s: (_ for _ in ()).throw(AssertionError("não deveria revisar")),
    )
    state = _state(
        spec_approved=True,
        spec={"test_plan": [{"id": "TC-1", "ac_id": "AC-001"}]},
    )

    out = spec_review_module.spec_review(state)

    assert out.status == "knowledge_ready"


def _register(email="gate@acme.com", company="Gate"):
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": company},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _hdr(token):
    return {"Authorization": f"Bearer {token}"}


def test_api_requires_and_approves_spec(target_repo):
    owner = _register()
    hdr = _hdr(owner["access_token"])
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": target_repo, "type": "dev"},
        headers=hdr,
    ).json()
    config = client.put(
        f"/projects/{project['id']}/config",
        json={"require_spec_approval": True},
        headers=hdr,
    )
    assert config.status_code == 200, config.text
    assert config.json()["require_spec_approval"] is True

    demand = client.post(
        "/demands",
        json={"title": "Doc", "description": "d", "project_id": project["id"], "kind": "docs"},
        headers=hdr,
    ).json()
    client.post(f"/demands/{demand['id']}/start", headers=hdr)

    waiting = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert waiting["status"] == "spec_ready"
    assert waiting["spec_approved"] is False
    assert waiting["spec"]

    resp = client.post(f"/demands/{demand['id']}/spec/approve", headers=hdr)
    assert resp.status_code == 200, resp.text

    approved = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert approved["spec_approved"] is True
    assert "spec_ready" in approved["status_history"]


def test_api_approve_rejects_when_not_waiting(target_repo):
    owner = _register("gate2@acme.com", "Gate2")
    hdr = _hdr(owner["access_token"])
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": target_repo, "type": "dev"},
        headers=hdr,
    ).json()
    demand = client.post(
        "/demands",
        json={"title": "Doc", "description": "d", "project_id": project["id"], "kind": "docs"},
        headers=hdr,
    ).json()

    resp = client.post(f"/demands/{demand['id']}/spec/approve", headers=hdr)

    assert resp.status_code == 409
