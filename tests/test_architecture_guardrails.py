"""F-055: gate estático de dependências entre camadas."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "architecture_check.py"
BASELINE = ROOT / ".architecture-baseline.txt"


def _run(root: Path, baseline: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--root",
            str(root),
            "--baseline",
            str(baseline),
            *args,
        ],
        capture_output=True,
        text=True,
    )


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_detects_layer_violations(tmp_path):
    _write(
        tmp_path / "app/api/routes/bad.py",
        "from app.db.session import SessionLocal\nimport httpx\n",
    )
    _write(
        tmp_path / "app/services/bad.py",
        "from app.db.session import SessionLocal\nfrom fastapi import HTTPException\n",
    )
    _write(
        tmp_path / "app/pipeline/nodes/bad.py",
        "from app.repositories.external.git_ops import get_git_provider\nimport subprocess\n",
    )
    _write(
        tmp_path / "app/pipeline/nodes/db_bad.py",
        "from app.db.session import SessionLocal\n",
    )
    _write(tmp_path / "app/services/ext_bad.py", "import httpx\n")
    _write(tmp_path / "app/services/orm_bad.py", "from app.db.models import User\n")
    _write(
        tmp_path / "app/api/routes/relative_bad.py",
        "from ...db.session import SessionLocal\n",
    )
    (tmp_path / ".architecture-baseline.txt").write_text("", encoding="utf-8")

    result = _run(tmp_path, tmp_path / ".architecture-baseline.txt")

    assert result.returncode == 1
    output = result.stdout
    for expected in (
        "route_no_persistence",
        "route_no_external",
        "service_no_persistence",
        "service_no_fastapi",
        "service_no_external",
        "node_no_persistence",
        "node_no_external",
        "orm_only_in_repositories",
    ):
        assert expected in output, expected


def test_existing_repo_passes_baseline():
    result = _run(ROOT, BASELINE)

    assert result.returncode == 0, result.stdout + result.stderr
    assert BASELINE.is_file()


def test_new_violation_fails_with_file_and_import(tmp_path):
    baseline = tmp_path / ".architecture-baseline.txt"
    baseline.write_text("", encoding="utf-8")
    _write(
        tmp_path / "app/api/routes/new_bad.py",
        "from sqlalchemy import select\n",
    )

    result = _run(tmp_path, baseline)

    assert result.returncode == 1
    assert "NEW" in result.stdout
    assert "app/api/routes/new_bad.py" in result.stdout
    assert "sqlalchemy" in result.stdout


def test_relative_import_is_resolved(tmp_path):
    _write(
        tmp_path / "app/api/routes/relative_only.py",
        "from ...db.session import SessionLocal\n",
    )
    baseline = tmp_path / ".architecture-baseline.txt"
    baseline.write_text("", encoding="utf-8")

    result = _run(tmp_path, baseline)

    assert result.returncode == 1
    assert "relative_only.py" in result.stdout
    assert "app.db.session" in result.stdout


def test_parse_error_fails_closed(tmp_path):
    _write(tmp_path / "app/api/routes/broken.py", "def broken(:\n")
    baseline = tmp_path / ".architecture-baseline.txt"
    baseline.write_text("", encoding="utf-8")

    result = _run(tmp_path, baseline)

    assert result.returncode == 1
    assert "parse_error" in result.stdout


def test_missing_app_dir_is_error(tmp_path):
    baseline = tmp_path / ".architecture-baseline.txt"
    baseline.write_text("", encoding="utf-8")

    result = _run(tmp_path, baseline)

    assert result.returncode == 2
    assert "não existe" in result.stderr


def test_stale_baseline_entry_fails(tmp_path):
    _write(tmp_path / "app/services/ok.py", "from app.repositories.user import UserRepository\n")
    baseline = tmp_path / ".architecture-baseline.txt"
    baseline.write_text(
        "route_no_persistence\tapp/api/routes/ghost.py\tapp.db.session\n",
        encoding="utf-8",
    )

    result = _run(tmp_path, baseline)

    assert result.returncode == 1
    assert "STALE" in result.stdout


def test_baseline_suppresses_known_violation(tmp_path):
    _write(tmp_path / "app/api/routes/bad.py", "from sqlalchemy import select\n")
    baseline = tmp_path / ".architecture-baseline.txt"
    baseline.write_text("", encoding="utf-8")

    updated = _run(tmp_path, baseline, "--update")
    assert updated.returncode == 0
    assert "ADDED" in updated.stdout
    assert _run(tmp_path, baseline).returncode == 0


def test_quality_runs_architecture_check():
    quality = (ROOT / "scripts" / "quality.sh").read_text(encoding="utf-8")
    assert "$PYTHON scripts/architecture_check.py" in quality


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-055-architecture-guardrails.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
