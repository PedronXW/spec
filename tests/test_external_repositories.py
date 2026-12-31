"""F-058: comunicação externa atrás de repositórios."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVICES = ROOT / "app" / "services"
EXTERNAL = ROOT / "app" / "repositories" / "external"


def test_external_repositories_exist():
    for name in ("git.py", "scanner.py", "preview.py", "queue.py"):
        assert (EXTERNAL / name).is_file(), name


def test_services_do_not_import_adapters_directly():
    forbidden = (
        "app.repositories.external.repo_scanner",
        "app.repositories.external.git_ops",
        "app.repositories.external.preview_local",
        "app.jobs.tasks",
    )
    for path in SERVICES.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for module in forbidden:
            assert module not in text, (path.name, module)


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-058-external-repositories.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
