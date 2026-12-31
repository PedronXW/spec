"""AC-001..004: chunking por arquivo e requires product/design."""

from fastapi.testclient import TestClient

from app.main import app
from app.pipeline.nodes import implement as module
from app.pipeline.nodes import review_battery as battery
from app.pipeline.state import Implementation, PipelineState

client = TestClient(app)


def _owner(email):
    return client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": "Acme"},
    ).json()


def _seed(hdr):
    assert client.post("/review-types/seed", headers=hdr).status_code == 200


def _state(company_id, kind, slugs, rules):
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id=company_id,
        title="t",
        description="d",
        kind=kind,
        knowledge={"review_slugs": slugs, "rules": rules},
        status="pr_ready",
    )


def test_requires_adds_product_and_design():
    owner = _owner("req1@acme.com")
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    _seed(hdr)

    selected = battery._selected_review_types(
        _state(
            owner["user"]["company_id"],
            "code",
            [],
            {"requires_product_design_review": True},
        )
    )

    slugs = [item["slug"] for item in selected]
    assert "product" in slugs
    assert "design" in slugs


def test_requires_disabled_is_ignored():
    owner = _owner("req2@acme.com")
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    _seed(hdr)
    assert client.put("/review-types/design", json={"enabled": False}, headers=hdr).status_code == 200

    selected = battery._selected_review_types(
        _state(
            owner["user"]["company_id"],
            "code",
            [],
            {"requires_product_design_review": True},
        )
    )

    slugs = [item["slug"] for item in selected]
    assert "product" in slugs
    assert "design" not in slugs


def test_requires_false_does_not_add():
    owner = _owner("req3@acme.com")
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    _seed(hdr)

    selected = battery._selected_review_types(
        _state(
            owner["user"]["company_id"],
            "code",
            ["security"],
            {"requires_product_design_review": False},
        )
    )

    assert [item["slug"] for item in selected] == ["security"]


def _state_impl():
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        plan="p",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        knowledge={},
        target_files=["app/a.py", "app/b.py", "app/c.py"],
        kind="code",
        status="analyzed",
    )


def test_chunking_generates_each_missing_file(monkeypatch):
    class FakeLLM:
        def __init__(self):
            self.calls = []

        def structured_output(self, schema, prompt, **kwargs):
            self.calls.append(prompt)
            if len(self.calls) == 1:
                return Implementation(files=[{"path": "app/a.py", "content": "A\n"}])
            if len(self.calls) == 2:
                return Implementation(files=[{"path": "app/b.py", "content": "B\n"}])
            return Implementation(files=[{"path": "app/c.py", "content": "C\n"}])

    fake = FakeLLM()
    monkeypatch.setattr(module, "LLMService", lambda: fake)
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(module, "build_repo_context", lambda url: "")

    out = module.implement(_state_impl())

    assert {f["path"] for f in out.implementation["files"]} == {
        "app/a.py",
        "app/b.py",
        "app/c.py",
    }
    assert len(fake.calls) == 3
    assert "app/b.py" in fake.calls[1]
    assert "app/c.py" in fake.calls[2]
