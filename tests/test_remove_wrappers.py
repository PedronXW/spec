"""F-062: wrappers/duplicatas removidos."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"


def test_removed_files_are_gone():
    for rel in (
        "app/repositories/company.py",
        "app/pipeline/persistence.py",
        "app/domain/errors.py",
        "app/api/routes/errors.py",
    ):
        assert not (ROOT / rel).exists(), rel


def test_nodes_use_pipeline_data_status():
    for path in (APP / "pipeline" / "nodes").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "pipeline.persistence" not in text, path.name
        assert "pipeline_data" in text or "persist_status" not in text, path.name


def test_routes_do_not_use_rbac_helper():
    for path in (APP / "api" / "routes").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "raise_rbac_error" not in text, path.name


def test_unused_dependencies_removed():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "typer" not in text
    assert "alembic" not in text


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-062-remove-wrappers.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
