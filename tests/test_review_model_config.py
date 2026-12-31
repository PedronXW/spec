"""AC-005: review battery usa model/temperature do ReviewType."""

from fastapi.testclient import TestClient

import app.repositories.external.llm_client as llm_module
from app.config import Settings
from app.main import app
from app.pipeline.nodes import review_battery as module
from app.pipeline.state import PipelineState


class _FakeLLM:
    last: dict = {}

    def __init__(self, settings=None, temperature=None):
        _FakeLLM.last = {"settings": settings, "temperature": temperature}

    def structured_output(self, schema, prompt, **kwargs):
        return schema(slug="x", verdict="approved", findings=[])


def _rt(model=None, temperature=None):
    return {
        "slug": "security",
        "name": "Security",
        "prompt": "p",
        "blocking_severities": [],
        "model": model,
        "temperature": temperature,
    }


def test_review_uses_type_model_and_temperature(monkeypatch):
    monkeypatch.setattr(module, "LLMService", _FakeLLM)

    out = module._run_review(_rt("qwen2.5-coder:7b", 0.7), "ctx")

    assert out["slug"] == "security"
    assert _FakeLLM.last["settings"].llm_model == "qwen2.5-coder:7b"
    assert _FakeLLM.last["temperature"] == 0.7


def test_review_falls_back_to_global(monkeypatch):
    monkeypatch.setattr(module, "LLMService", _FakeLLM)

    module._run_review(_rt(None, None), "ctx")

    assert _FakeLLM.last["settings"].llm_model == Settings().llm_model
    assert _FakeLLM.last["temperature"] is None


def test_llm_service_uses_temperature(monkeypatch):
    captured: dict = {}

    def fake_chat(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(llm_module, "ChatOllama", fake_chat)
    llm_module.LLMService(settings=Settings(_env_file=None), temperature=None)._chat()
    assert captured["temperature"] == 0
    llm_module.LLMService(settings=Settings(_env_file=None), temperature=0.3)._chat()
    assert captured["temperature"] == 0.3


def test_selected_review_types_includes_model_and_temperature():
    client = TestClient(app)
    reg = client.post(
        "/auth/register",
        json={
            "email": "rt-config@acme.com",
            "password": "Str0ngPass!x",
            "company_name": "Acme",
        },
    ).json()
    hdr = {"Authorization": f"Bearer {reg['access_token']}"}
    created = client.post(
        "/review-types",
        json={
            "slug": "custom",
            "name": "Custom",
            "description": "d",
            "prompt": "p",
            "blocking_severities": [],
            "model": "qwen2.5-coder:7b",
            "temperature": 0.4,
        },
        headers=hdr,
    )
    assert created.status_code == 200, created.text

    state = PipelineState(
        demand_id="d",
        project_id="p",
        company_id=reg["user"]["company_id"],
        title="t",
        description="d",
        knowledge={"review_slugs": ["custom"]},
        status="pr_ready",
    )
    selected = module._selected_review_types(state)

    assert selected
    assert selected[0]["model"] == "qwen2.5-coder:7b"
    assert selected[0]["temperature"] == 0.4
