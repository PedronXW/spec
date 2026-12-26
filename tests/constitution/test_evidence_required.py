"""C-EVID-001: a regra de evidência é declarada (fortalecida na F-018)."""

from pathlib import Path


def test_evidence_rule_is_declared_until_merovingian():
    root = Path(__file__).resolve().parents[2]
    constitution = (root / "docs" / "constitution.md").read_text(encoding="utf-8")
    assert "C-EVID-001" in constitution
    checks = (root / "scripts" / "constitution" / "checks.py").read_text(encoding="utf-8")
    assert "def check_evidence" in checks
