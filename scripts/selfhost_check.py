"""Checklist de self-host (sem rede)."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def problems(env: dict) -> list[str]:
    issues: list[str] = []
    jwt = env.get("JWT_SECRET", "")
    if len(jwt) < 32 or jwt in {"change-me", "secret"}:
        issues.append("JWT_SECRET ausente/curto/placeholder")
    if not env.get("DATABASE_URL"):
        issues.append("DATABASE_URL ausente")
    cors = env.get("CORS_ORIGINS", "")
    if not cors.startswith("https://") or "localhost" in cors:
        issues.append("CORS_ORIGINS deve ser https explícito")
    if not (ROOT / "docs" / "self-host.md").is_file():
        issues.append("docs/self-host.md ausente")
    return issues


def main(env: dict | None = None) -> int:
    issues = problems(os.environ if env is None else env)
    for issue in issues:
        print(f"problem: {issue}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
