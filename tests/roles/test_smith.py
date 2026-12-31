"""F-028: Smith determinístico."""

from app.domain.contracts import ReviewVerdict
from app.services.delivery_agents.smith import smith_review


def _artifact(path="app/x.py", content="def add(a, b):\n    return a + b\n"):
    return {"path": path, "content": content}


def test_compile_error():
    verdict = smith_review([_artifact(content="def broken(:\n")])
    assert isinstance(verdict, ReviewVerdict)
    assert verdict.status == "changes_required"
    assert verdict.findings[0].severity == "critical"
    assert verdict.findings[0].file == "app/x.py"


def test_secret():
    verdict = smith_review(
        [_artifact(content='API_KEY = "sk-abcdefghijklmnopqrstuvwx"\n')]
    )
    assert verdict.status == "changes_required"
    assert any(finding.severity in {"critical", "high"} for finding in verdict.findings)


def test_scope_and_destructive():
    verdict = smith_review(
        [
            _artifact("app/other.py", "X = 1\n"),
            _artifact("app/x.py", "import os\nos.system('rm -rf /')\n"),
        ],
        allowed_paths=["app/x.py"],
    )
    assert verdict.status == "changes_required"
    severities = {finding.severity for finding in verdict.findings}
    assert "high" in severities
    assert any(finding.file == "app/other.py" for finding in verdict.findings)


def test_clean_and_deterministic():
    first = smith_review([_artifact()])
    second = smith_review([_artifact()])
    assert first.status == "approved"
    assert first.findings == []
    assert first == second
