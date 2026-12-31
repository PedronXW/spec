"""Testes da S007 — Implementer (sandbox)."""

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
    """Injeta LLM fake para classify/analyze/implement."""
    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        name = getattr(schema, "__name__", "")
        if name == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if name == "Analysis":
            return schema(
                plan="Implementar endpoint X.",
                acceptance_criteria=[{"id": "AC-001", "description": "X implementado"}],
            )
        if name == "Tests":
            return schema(
                files=[
                    {
                        "path": "tests/test_ac001.py",
                        "content": "def test_x():\n    assert True\n",
                        "ac_id": "AC-001",
                    }
                ]
            )
        if name == "Implementation":
            return schema(
                files=[{"path": "src/feature.py", "content": "def feature():\n    return True\n"}]
            )
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)


def test_ac002_sandbox_provider_local():
    """AC-002: SandboxProvider ABC + LocalSandboxProvider (temp dir)."""
    from app.repositories.external.sandbox import LocalSandboxProvider, SandboxProvider

    assert issubclass(LocalSandboxProvider, SandboxProvider)

    provider = LocalSandboxProvider()
    with provider.prepare() as workdir:
        assert workdir is not None
        from pathlib import Path

        assert Path(workdir).is_dir()
        provider.apply([{"path": "a.txt", "content": "hello"}])
        assert (Path(workdir) / "a.txt").read_text() == "hello"


def test_ac001_implement_produz_mudancas_e_persiste(fake_llm, target_repo):
    """AC-001: nó implement produz FileChange[] e persiste em implementation."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/start", headers=hdr)
    assert resp.status_code == 200, resp.text

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert "implemented" in data["status_history"]
    assert data["implementation"]["files"]
    assert data["implementation"]["files"][0]["path"] == "src/feature.py"


def test_ac003_implement_registra_arquivos_alterados(fake_llm, target_repo):
    """AC-003: implement executa no sandbox e registra arquivos alterados."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    files = data["implementation"]["files"]
    assert all("path" in f and "content" in f for f in files)
    assert len(files) >= 1


def test_ac004_implement_avanca_para_implemented(fake_llm, target_repo):
    """AC-004: demanda avança para implemented; status_history registra."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert data["status_history"][:4] == [
        "queued",
        "classified",
        "knowledge_ready",
        "analyzed",
    ]
    assert "tests_authored" in data["status_history"]
    assert "implemented" in data["status_history"]


def test_implement_fallback_sem_llm(target_repo):
    """Fallback: sem LLM, implement gera arquivo simples determinístico."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/start", headers=hdr)
    assert resp.status_code == 200, resp.text

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert "implemented" in data["status_history"]
    assert data["implementation"]["files"][0]["path"].endswith(".py")


def test_sandbox_rejeita_path_fora_do_workdir():
    """Segurança: apply rejeita path traversal e caminhos absolutos."""
    from pathlib import Path

    from app.repositories.external.sandbox import LocalSandboxProvider

    provider = LocalSandboxProvider()
    with provider.prepare() as workdir:
        root = Path(workdir)
        for bad in ["../escape.txt", "/etc/passwd", "a/../../escape.txt"]:
            try:
                provider.apply([{"path": bad, "content": "x"}])
                raise AssertionError(f"deveria rejeitar: {bad}")
            except ValueError:
                pass
        # caminho válido funciona
        provider.apply([{"path": "sub/file.txt", "content": "ok"}])
        assert (root / "sub" / "file.txt").read_text() == "ok"