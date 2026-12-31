"""F-029: Smith LLM review."""

from app.domain.contracts import Finding, ReviewVerdict
from app.services.delivery_agents.smith_llm import llm_review, review_artifacts
from app.services.gateway import GatewayError, GatewayResult


class FakeGateway:
    def __init__(self, verdict=None, fail=False):
        self.verdict = verdict
        self.fail = fail
        self.calls = []

    def structured_output(self, schema, prompt, *, stage="default", model=None):
        self.calls.append({"schema": schema, "prompt": prompt, "stage": stage, "model": model})
        if self.fail:
            raise GatewayError("falha")
        return GatewayResult(
            data=self.verdict,
            provider="fake",
            model=model or "m",
            usage=[],
        )


def _artifact(path="app/x.py", content="def add(a, b):\n    return a + b\n"):
    return {"path": path, "content": content}


def test_llm_review_calls_gateway():
    verdict = ReviewVerdict(status="approved", findings=[])
    gateway = FakeGateway(verdict=verdict)
    out = llm_review([_artifact()], gateway, stage="review")
    assert out == verdict
    call = gateway.calls[0]
    assert call["schema"] is ReviewVerdict
    assert call["stage"] == "review"
    assert "app/x.py" in call["prompt"]
    assert "def add" in call["prompt"]


def test_gateway_failure_is_fail_closed():
    out = llm_review([_artifact()], FakeGateway(fail=True), stage="review")
    assert out.status == "changes_required"
    assert out.findings[0].severity == "high"


def test_combined_review_and_dedupe():
    llm_high = ReviewVerdict(
        status="changes_required",
        findings=[
            Finding(severity="high", file="app/x.py", issue="problema semantico"),
            Finding(severity="high", file="app/x.py", issue="problema semantico"),
        ],
    )
    combined = review_artifacts(
        [_artifact(content="def broken(:\n")],
        FakeGateway(verdict=llm_high),
        stage="review",
    )
    assert combined.status == "changes_required"
    issues = [(f.file, f.issue) for f in combined.findings]
    assert len(issues) == len(set(issues))
    assert any(f.severity == "critical" for f in combined.findings)

    clean = review_artifacts(
        [_artifact()], FakeGateway(verdict=ReviewVerdict(status="approved")), stage="review"
    )
    assert clean.status == "approved"
