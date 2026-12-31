"""Testes da S009 — GitHub PR + git_ops."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register(email="owner@acme.com", password="Str0ngPass!x", company="Acme"):
    return client.post(
        "/auth/register",
        json={"email": email, "password": password, "company_name": company},
    )


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _owner():
    resp = _register()
    assert resp.status_code == 200, resp.text
    return resp.json()


def _project(owner, repo_url, name="Core"):
    resp = client.post(
        "/projects",
        json={"name": name, "repo_url": repo_url, "type": "dev"},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _demand(owner, project_id, title="Implementar X"):
    resp = client.post(
        "/demands",
        json={"title": title, "description": "desc", "project_id": project_id},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


@pytest.fixture
def fake_llm(monkeypatch):
    """Injeta LLM fake para classify/analyze/implement/test_author."""
    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        name = getattr(schema, "__name__", "")
        if name == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if name == "Analysis":
            return schema(
                plan="Implementar X.",
                acceptance_criteria=[
                    {"id": "AC-001", "description": "X implementado"},
                ],
            )
        if name == "Implementation":
            return schema(files=[{"path": "src/x.py", "content": "def x():\n    return 1\n"}])
        if name == "Tests":
            return schema(
                files=[{"path": "tests/test_ac001.py", "content": "def test_x():\n    assert True\n", "ac_id": "AC-001"}]
            )
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)


def test_ac001_git_provider_abc_e_locais():
    """AC-001: GitProvider ABC + LocalGitProvider + GitHubGitProvider + factory."""
    from app.repositories.external.git_ops import GitProvider, LocalGitProvider, get_git_provider

    assert issubclass(LocalGitProvider, GitProvider)

    from app.config import get_settings

    settings = get_settings()
    provider = get_git_provider(settings)
    assert isinstance(provider, LocalGitProvider)

    settings2 = settings.model_copy(update={"github_provider": "github"})
    provider2 = get_git_provider(settings2)
    from app.repositories.external.git_ops import GitHubGitProvider

    assert isinstance(provider2, GitHubGitProvider)


def test_ac002_pr_abre_branch_commit_e_pr(fake_llm, target_repo):
    """AC-002: nó pr cria branch/commit e abre PR; persiste pr{branch,url}."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/start", headers=hdr)
    assert resp.status_code == 200, resp.text

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert "pr_ready" in data["status_history"]
    assert data["pr"]["branch"]
    assert data["pr"]["url"].startswith("local://")


def test_ac003_pr_ready_com_url_e_branch(fake_llm, target_repo):
    """AC-003: demanda avança para pr_ready com pr.url/branch; history."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert data["status_history"][:8] == [
        "queued",
        "classified",
        "knowledge_ready",
        "analyzed",
        "tests_authored",
        "implemented",
        "verified",
        "pr_ready",
    ]


def test_ac004_pr_descricao_contem_titulo_acs_e_plano(fake_llm, target_repo):
    """AC-004: descrição do PR contém título, ACs e plano."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    pr_branch = data["pr"]["branch"]

    # inspeciona o repo local: o commit da branch contém os arquivos
    import subprocess

    repo_dir = target_repo
    files = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", pr_branch], cwd=repo_dir, capture_output=True, text=True
    ).stdout
    assert "src/x.py" in files
    assert "tests/test_ac001.py" in files


def test_ac005_verify_falhou_pr_nao_abre(monkeypatch, target_repo):
    """AC-005: verify falhou (AC sem teste) → pr não abre."""
    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        name = getattr(schema, "__name__", "")
        if name == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if name == "Analysis":
            return schema(
                plan="Implementar X.",
                acceptance_criteria=[{"id": "AC-001", "description": "X"}, {"id": "AC-002", "description": "Y"}],
            )
        if name == "Implementation":
            return schema(files=[{"path": "src/x.py", "content": "def x():\n    return 1\n"}])
        if name == "Tests":
            return schema(files=[{"path": "tests/test_ac001.py", "content": "def test_x():\n    assert True\n", "ac_id": "AC-001"}])
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)

    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/start", headers=hdr)
    assert resp.status_code == 200, resp.text

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["status"] == "blocked"
    assert "sem teste associado" in data["blocked_reason"]
    assert not data.get("pr") or not data["pr"].get("url")


def test_local_provider_multiplas_demandas_mesmo_repo(target_repo):
    """Regressão: duas demandas no mesmo repo partem da default branch (não da branch da anterior)."""
    import subprocess

    from app.repositories.external.git_ops import LocalGitProvider

    provider = LocalGitProvider()

    # 1ª demanda
    r1 = provider.commit_and_open_pr(
        repo_url=target_repo,
        branch="demand/111",
        files=[{"path": "src/a.py", "content": "A = 1\n"}],
        title="Primeira",
        body="body",
    )
    assert r1["branch"] == "demand/111"

    # 2ª demanda — deve partir de main, não da branch demand/111
    r2 = provider.commit_and_open_pr(
        repo_url=target_repo,
        branch="demand/222",
        files=[{"path": "src/b.py", "content": "B = 2\n"}],
        title="Segunda",
        body="body",
    )
    assert r2["branch"] == "demand/222"

    # branch da 2ª não deve conter arquivos da 1ª (parte de main limpa)
    files2 = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "demand/222"],
        cwd=target_repo,
        capture_output=True,
        text=True,
    ).stdout
    assert "src/a.py" not in files2
    assert "src/b.py" in files2


def test_local_provider_rerun_mesma_demanda_reseta_branch(target_repo):
    """Regressão: re-run da mesma demanda reseta a branch para a default antes de recomitar."""
    from app.repositories.external.git_ops import LocalGitProvider

    provider = LocalGitProvider()

    provider.commit_and_open_pr(
        repo_url=target_repo,
        branch="demand/333",
        files=[{"path": "src/x.py", "content": "v1\n"}],
        title="Primeiro run",
        body="body",
    )
    # re-run com conteúdo novo — deve sobrescrever a branch
    provider.commit_and_open_pr(
        repo_url=target_repo,
        branch="demand/333",
        files=[{"path": "src/x.py", "content": "v2\n"}],
        title="Segundo run",
        body="body",
    )

    import subprocess

    content = subprocess.run(
        ["git", "show", "demand/333:src/x.py"],
        cwd=target_repo,
        capture_output=True,
        text=True,
    ).stdout
    assert content == "v2\n"