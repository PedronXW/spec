"""Testes da F2 — Criação de repositório GitHub + projetos privados."""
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


class FakeGithubSettings:
    github_token = "test-token"
    github_provider = "github"
    github_repos_private = True


@pytest.fixture
def github_settings(monkeypatch):
    """Força settings com provider github para os testes de criação de repo."""
    import app.services.project as project_service

    monkeypatch.setattr(project_service, "get_settings", lambda: FakeGithubSettings())


def test_ac001_create_repo_cria_projeto_com_url(monkeypatch, github_settings):
    """AC-001: POST /projects com create_repo cria repo e usa URL resultante."""
    from app.repositories.external.git_ops import GitHubGitProvider

    captured = {}

    def fake_create_repo(self, name, description="", private=True):
        captured.update({"name": name, "private": private})
        return f"https://github.com/acme/{name}"

    monkeypatch.setattr(GitHubGitProvider, "create_repository", fake_create_repo)

    owner = _owner()
    resp = client.post(
        "/projects",
        json={"name": "Novo Repo", "create_repo": {"name": "novo-repo", "description": "Meu repo"}},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["id"]
    assert data["repo_url"] == "https://github.com/acme/novo-repo"
    assert captured["name"] == "novo-repo"


def test_ac002_repo_privado_por_default(monkeypatch, github_settings):
    """AC-002: repo criado privado por default (private=true)."""
    from app.repositories.external.git_ops import GitHubGitProvider

    captured = {}

    def fake_create_repo(self, name, description="", private=True):
        captured["private"] = private
        return f"https://github.com/acme/{name}"

    monkeypatch.setattr(GitHubGitProvider, "create_repository", fake_create_repo)

    owner = _owner()
    client.post(
        "/projects",
        json={"name": "Priv", "create_repo": {"name": "priv-repo"}},
        headers=_auth_header(owner["access_token"]),
    )
    assert captured["private"] is True


def test_ac003_config_expoe_repo_private(monkeypatch, github_settings):
    """AC-003: GET/PUT config expõe/atualiza repo_private, repo_name, repo_description."""
    from app.repositories.external.git_ops import GitHubGitProvider

    monkeypatch.setattr(
        GitHubGitProvider,
        "create_repository",
        lambda self, name, description="", private=True: f"https://github.com/acme/{name}",
    )

    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    project = client.post(
        "/projects",
        json={"name": "Cfg", "create_repo": {"name": "cfg-repo", "description": "desc inicial", "private": False}},
        headers=hdr,
    ).json()
    pid = project["id"]

    # política github_repos_private=True → repo_private True mesmo com private:false
    cfg = client.get(f"/projects/{pid}/config", headers=hdr).json()
    assert cfg["repo_private"] is True
    assert cfg["repo_name"] == "cfg-repo"
    assert cfg["repo_description"] == "desc inicial"

    upd = client.put(f"/projects/{pid}/config", json={"repo_private": False, "repo_description": "nova desc"}, headers=hdr)
    assert upd.status_code == 200, upd.text
    assert upd.json()["repo_private"] is False
    assert upd.json()["repo_description"] == "nova desc"


def test_private_forcado_quando_github_repos_private(monkeypatch, github_settings):
    """Política: com github_repos_private=True, private=false do cliente é ignorado."""
    from app.repositories.external.git_ops import GitHubGitProvider

    captured = {}

    def fake_create_repo(self, name, description="", private=True):
        captured["private"] = private
        return f"https://github.com/acme/{name}"

    monkeypatch.setattr(GitHubGitProvider, "create_repository", fake_create_repo)

    owner = _owner()
    client.post(
        "/projects",
        json={"name": "Forcado", "create_repo": {"name": "forcado-repo", "private": False}},
        headers=_auth_header(owner["access_token"]),
    )
    assert captured["private"] is True  # privado forçado pela política


def test_ac004_sem_token_da_400(monkeypatch, github_settings):
    """AC-004: criar repo sem token configurado → 400."""
    import app.services.project as project_service

    class NoTokenSettings:
        github_token = ""
        github_provider = "github"
        github_repos_private = True

    monkeypatch.setattr(project_service, "get_settings", lambda: NoTokenSettings())

    owner = _owner()
    resp = client.post(
        "/projects",
        json={"name": "SemToken", "create_repo": {"name": "x"}},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 400
    assert "token" in resp.json()["detail"].lower()


def test_ac005_create_repo_frontend_payload():
    """AC-005: payload do frontend inclui create_repo sem exigir repo_url (schema)."""
    from app.api.schemas import ProjectCreate

    p = ProjectCreate(name="X", create_repo={"name": "x"})
    assert p.repo_url is None
    assert p.create_repo.name == "x"
    assert p.create_repo.private is None  # default privado resolvido no service