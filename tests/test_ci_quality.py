"""F-025: contrato do CI e do script de qualidade."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
QUALITY = ROOT / "scripts" / "quality.sh"

CHECKS = [
    "secrets",
    "logs",
    "provider_keys",
    "gate",
    "tenant",
    "sandbox",
    "data",
    "ops",
    "route_auth",
    "auth",
    "language",
    "evidence",
]


def test_workflow_contract():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "pull_request" in text
    assert "push" in text
    assert "scripts/quality.sh" in text
    assert "3.12" in text
    assert "pip install" in text


def test_quality_script_contract():
    text = QUALITY.read_text(encoding="utf-8")
    assert "ruff check app tests" in text
    assert "pytest" in text
    assert "check_rules.py" in text
    for name in CHECKS:
        assert f"checks.py {name}" in text
    proc = subprocess.run(["bash", "-n", str(QUALITY)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


def test_workflow_uses_quality_script():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "bash scripts/quality.sh" in text or "./scripts/quality.sh" in text


def test_checks_list_matches_gate():
    text = QUALITY.read_text(encoding="utf-8")
    assert text.count("checks.py") >= len(CHECKS)
