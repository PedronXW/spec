"""F-059: nodes do pipeline sem acesso direto a DB."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODES = ROOT / "app" / "pipeline" / "nodes"
BASELINE = ROOT / ".architecture-baseline.txt"


def test_pipeline_data_service_exists():
    from app.services.pipeline_data import (
        load_knowledge,
        project_info,
        review_types,
        update_status,
    )

    assert all(callable(fn) for fn in (project_info, load_knowledge, review_types, update_status))


def test_nodes_do_not_touch_db_or_repositories():
    for path in NODES.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for forbidden in (
            "SessionLocal",
            "app.db.session",
            "app.db.models",
        ):
            assert forbidden not in text, (path.name, forbidden)


def test_persistence_is_delegated_to_pipeline_data():
    assert not (ROOT / "app" / "pipeline" / "persistence.py").exists()
    for path in NODES.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "pipeline.persistence" not in text, path.name


def test_baseline_has_no_node_persistence():
    lines = BASELINE.read_text(encoding="utf-8").splitlines()
    assert not [line for line in lines if line.startswith("node_no_persistence")]


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-059-pipeline-service-context.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
