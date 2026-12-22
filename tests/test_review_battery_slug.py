"""Review battery: slug persistido é o do ReviewType configurado."""

from app.pipeline.nodes import review_battery as module


class _FakeLLM:
    def structured_output(self, schema, prompt):
        return schema(slug="wrong", verdict="approved", findings=[])


def test_slug_bound_to_configured_type(monkeypatch):
    monkeypatch.setattr(module, "LLMService", lambda: _FakeLLM())
    rt = {
        "slug": "security",
        "name": "Security",
        "prompt": "p",
        "blocking_severities": [],
    }
    assert module._run_review(rt, "ctx")["slug"] == "security"
