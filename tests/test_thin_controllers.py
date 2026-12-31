"""F-057: rotas finas para deliveries/events/tokens."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUTES = ROOT / "app" / "api" / "routes"
BASELINE = ROOT / ".architecture-baseline.txt"


def test_routes_do_not_touch_persistence_or_repositories():
    for name in ("deliveries.py", "events.py", "tokens.py"):
        text = (ROUTES / name).read_text(encoding="utf-8")
        for forbidden in (
            "SessionLocal",
            "select(",
            "db.get(",
            "ProjectRepository",
            "app.db.models",
            "app.db.session",
        ):
            assert forbidden not in text, (name, forbidden)


def test_use_case_services_exist():
    for name in ("delivery.py", "event.py", "token.py"):
        assert (ROOT / "app" / "services" / name).is_file(), name


def test_baseline_has_no_route_violations():
    lines = BASELINE.read_text(encoding="utf-8").splitlines()
    assert not [line for line in lines if line.startswith("route_no_")]


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-057-thin-controllers-errors.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
