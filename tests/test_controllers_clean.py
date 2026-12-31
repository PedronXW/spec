"""F-063: sem tratamento redundante de RBAC nas rotas."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUTES = ROOT / "app" / "api" / "routes"


def test_no_redundant_rbac_try_except():
    for path in ROUTES.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for header in (
            "except (PermissionDenied, NotFound):",
            "except PermissionDenied:",
            "except NotFound:",
        ):
            if header not in text:
                continue
            # o handler só pode existir se não for um relançamento puro
            for block in text.split(header)[1:]:
                first = next((line.strip() for line in block.splitlines() if line.strip()), "")
                assert first != "raise", (path.name, header)


def test_global_handlers_exist():
    main = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert "exception_handler(NotFound)" in main
    assert "exception_handler(PermissionDenied)" in main


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-063-controllers-clean.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
