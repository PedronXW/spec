"""F-052: self-host e real gate."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL_GATE = ROOT / "scripts" / "real_gate.py"
SELFHOST = ROOT / "scripts" / "selfhost_check.py"
DOCS = ROOT / "docs" / "self-host.md"

FULL_ENV = {
    "GITHUB_APP_ID": "1",
    "GITHUB_APP_PRIVATE_KEY": "key",
    "GITHUB_WEBHOOK_SECRET": "secret",
    "STRIPE_SECRET_KEY": "sk",
    "STRIPE_WEBHOOK_SECRET": "whsec",
    "SUPABASE_JWT_SECRET": "sup",
    "OPENROUTER_API_KEY": "or",
    "JWT_SECRET": "x" * 40,
    "DATABASE_URL": "postgresql://user:pass@db/app",
    "CORS_ORIGINS": "https://app.example.com",
}


def _run(script: Path, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script)],
        cwd=ROOT,
        env={"PATH": os.environ.get("PATH", ""), **env},
        capture_output=True,
        text=True,
    )


def test_real_gate():
    missing = _run(REAL_GATE, {})
    assert missing.returncode == 1
    assert "GITHUB_APP_ID" in missing.stdout
    assert _run(REAL_GATE, FULL_ENV).returncode == 0


def test_selfhost_check():
    assert _run(SELFHOST, {}).returncode == 1
    assert _run(SELFHOST, FULL_ENV).returncode == 0
    bad = dict(FULL_ENV, JWT_SECRET="change-me")
    assert _run(SELFHOST, bad).returncode == 1
    localhost = dict(FULL_ENV, CORS_ORIGINS="http://localhost:3000")
    assert _run(SELFHOST, localhost).returncode == 1


def test_selfhost_docs():
    text = DOCS.read_text(encoding="utf-8")
    assert "docker compose" in text
    assert "JWT_SECRET" in text
    assert "CORS_ORIGINS" in text
