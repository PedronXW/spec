"""F-054: remove código morto sem quebrar o app."""

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

REMOVED_MODULES = [
    "app.billing",
    "app.architect",
    "app.eval",
    "app.repositories.external.auth.oidc",
    "app.repositories.external.auth.workos",
    "app.repositories.external.github_app",
    "app.repositories.external.slack",
    "app.repositories.external.kanban",
    "app.services.delivery_agents.assembly",
    "app.services.delivery_agents.assembly_loop",
    "app.services.delivery_agents.human_gate",
    "app.domain.review",
]

REMOVED_DIRS = [
    "app/billing",
    "app/architect",
    "app/eval",
    "tests/architect",
    "tests/billing",
    "tests/eval",
]


def test_removed_modules_are_gone():
    for name in REMOVED_MODULES:
        try:
            spec = importlib.util.find_spec(name)
        except ModuleNotFoundError:
            spec = None
        assert spec is None, name


def test_removed_models_and_settings_are_gone():
    import app.db.models as models
    from app.config import Settings
    from app.domain.capabilities import DEFAULT_CAPABILITIES

    assert not hasattr(models, "CreditWallet")
    assert not hasattr(models, "UsageRecord")
    assert "assembly" not in DEFAULT_CAPABILITIES
    assert "architect_tools" not in DEFAULT_CAPABILITIES
    for field in (
        "stripe_secret_key",
        "workos_client_id",
        "workos_client_secret",
        "workos_redirect_uri",
        "github_app_id",
        "github_app_private_key",
        "github_webhook_secret",
    ):
        assert field not in Settings.model_fields, field


def test_app_still_imports_and_exposes_routes():
    from app.main import create_app

    app = create_app()
    paths = set(app.openapi()["paths"])
    for expected in ("/auth/login", "/projects", "/demands", "/tokens", "/events"):
        assert expected in paths, expected


def test_removed_tests_and_dirs_are_gone():
    for rel in REMOVED_DIRS:
        assert not (REPO_ROOT / rel).exists(), rel

    for rel in (
        "docs/features/F-032-github-app.md",
        "docs/features/F-034-assembly-engine.md",
        "docs/features/F-035-assembly-loop.md",
        "docs/features/F-036-human-gate.md",
        "docs/features/F-037-tool-registry.md",
        "docs/features/F-038-docs-tools.md",
        "docs/features/F-039-test-generator.md",
        "docs/features/F-040-billing-core.md",
        "docs/features/F-041-stripe-webhook.md",
        "docs/features/F-044-assist-factory.md",
        "docs/features/F-045-stripe-checkout.md",
        "docs/features/F-046-slack-kanban.md",
        "docs/features/F-048-oidc-sso.md",
        "docs/features/F-049-workos-sso.md",
        "docs/features/F-051-eval-replay.md",
        "tests/auth/test_oidc.py",
        "tests/auth/test_workos.py",
        "tests/integrations/test_github_app.py",
        "tests/integrations/test_slack_kanban.py",
        "tests/roles/test_assembly.py",
        "tests/roles/test_assembly_loop.py",
        "tests/roles/test_human_gate.py",
    ):
        assert not (REPO_ROOT / rel).exists(), rel


def test_readme_no_longer_announces_removed_features():
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8").lower()
    for term in ("billing", "workos", "stripe", "slack", "kanban", "github app"):
        assert term not in text, term


def test_docs_feature_cites_acs():
    content = (
        REPO_ROOT / "docs/features/F-054-dead-code-cleanup.md"
    ).read_text(encoding="utf-8")
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
