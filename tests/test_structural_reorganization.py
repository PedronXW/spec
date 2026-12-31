"""F-061: árvore enxuta do app."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
OLD_PACKAGES = (
    "auth", "tokens", "events", "scim", "projects", "runner",
    "integrations", "llm", "roles", "preview", "contracts", "config",
)


def test_app_has_few_top_level_dirs():
    dirs = sorted(p.name for p in APP.iterdir() if p.is_dir() and p.name != "__pycache__")
    assert len(dirs) <= 8, dirs
    assert dirs == ["api", "cli", "db", "domain", "jobs", "pipeline", "repositories", "services"]


def test_old_packages_are_gone():
    for name in OLD_PACKAGES:
        assert not (APP / name).exists(), name


def test_moved_modules_import():
    from app.config import Settings
    from app.db.checkpoint import SqlAlchemyCheckpointSaver
    from app.domain.contracts import Event
    from app.repositories.external.auth import verify_supabase_token
    from app.repositories.external.repo_scanner import scan_repo
    from app.services.delivery_agents.orchestrator import run_delivery
    from app.services.event_store import append_event

    assert all((Settings, SqlAlchemyCheckpointSaver, Event, verify_supabase_token))
    assert all((scan_repo, run_delivery, append_event))


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-061-structural-reorganization.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
