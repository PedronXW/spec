"""Testes da F-005 — revisões por projeto (escopo empresa)."""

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


def _owner(email="owner@acme.com", company="Acme"):
    resp = _register(email=email, company=company)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _project(owner, repo_url, name="Core", type="dev"):
    resp = client.post(
        "/projects",
        json={"name": name, "repo_url": repo_url, "type": type},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    project = resp.json()
    client.put(
        f"/projects/{project['id']}/config",
        json={
            "types": {
                "dev": {"requires_product_design_review": False, "required_reviews": []},
                "ml": {"requires_product_design_review": False, "required_reviews": []},
                "data_engineering": {"requires_product_design_review": False, "required_reviews": []},
            }
        },
        headers=_auth_header(owner["access_token"]),
    )
    return project


def _demand(owner, project_id, title="Implementar X", kind="code"):
    resp = client.post(
        "/demands",
        json={"title": title, "description": "desc", "project_id": project_id, "kind": kind},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _seed(owner):
    client.post("/review-types/seed", headers=_auth_header(owner["access_token"]))


@pytest.fixture
def fake_llm_ok(monkeypatch):
    """LLM fake: revisões sem findings bloqueantes → approved, ecoando o slug do tipo."""

    _NAME_TO_SLUG = {
        "Security Review": "security",
        "Performance Review": "performance",
        "Correctness Review": "correctness",
        "Code Quality Review": "quality",
        "Tests Review": "tests",
        "Compatibility Review": "compat",
    }

    def _slug_from_prompt(prompt: str) -> str:
        # prompt = "Você é um revisor de código ({name}). ..."
        start = prompt.index("(") + 1
        end = prompt.index(")", start)
        name = prompt[start:end].strip()
        return _NAME_TO_SLUG.get(name, name.lower())

    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        name = getattr(schema, "__name__", "")
        if name == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if name == "Analysis":
            return schema(
                plan="Implementar X.",
                acceptance_criteria=[{"id": "AC-001", "description": "X"}],
            )
        if name == "Implementation":
            return schema(files=[{"path": "src/x.py", "content": "def x():\n    return 1\n"}])
        if name == "Tests":
            return schema(files=[{"path": "tests/test_ac001.py", "content": "def test_x():\n    assert True\n", "ac_id": "AC-001"}])
        if name == "ReviewResult":
            return schema(
                slug=_slug_from_prompt(prompt),
                verdict="approved",
                findings=[{"severity": "low", "file": "src/x.py", "issue": "cosmético", "suggestion": "melhorar"}],
            )
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)


def test_ac001_review_type_escopado_por_empresa(target_repo):
    """AC-001: ReviewType ganha company_id; seed e CRUD operam só na empresa do ator."""
    owner_a = _owner(company="Acme")
    hdr_a = _auth_header(owner_a["access_token"])
    _seed(owner_a)

    owner_b = _owner(email="b@beta.com", company="Beta")
    hdr_b = _auth_header(owner_b["access_token"])

    lista_a = client.get("/review-types", headers=hdr_a).json()
    assert len(lista_a) == 8
    assert all(rt["company_id"] == owner_a["user"]["company_id"] for rt in lista_a)

    # empresa B não vê as revisões de A
    lista_b = client.get("/review-types", headers=hdr_b).json()
    assert lista_b == []

    # CRUD de B cria só em B
    created = client.post(
        "/review-types",
        json={"slug": "custom", "name": "Custom", "description": "d", "prompt": "p", "blocking_severities": ["high"]},
        headers=hdr_b,
    )
    assert created.status_code == 200, created.text
    assert created.json()["company_id"] == owner_b["user"]["company_id"]

    # A não vê o custom de B; B vê custom + pode seedar bases
    assert all(rt["slug"] != "custom" for rt in client.get("/review-types", headers=hdr_a).json())
    _seed(owner_b)
    assert len(client.get("/review-types", headers=hdr_b).json()) == 9


def test_ac002_process_spec_vira_selecao_de_revisoes(target_repo):
    """AC-002: process_spec (texto) é substituído por review_slugs (lista)."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    _seed(owner)
    project = _project(owner, target_repo)
    project_id = project["id"]

    config = client.get(f"/projects/{project_id}/config", headers=hdr).json()
    assert "process_spec" not in config
    assert "review_slugs" in config
    # default = as 6 bases seedadas da empresa
    assert set(config["review_slugs"]) == {
        "security",
        "performance",
        "correctness",
        "quality",
        "tests",
        "compat",
        "product",
        "design",
    }

    update = client.put(
        f"/projects/{project_id}/config",
        json={"review_slugs": ["security", "tests"]},
        headers=hdr,
    )
    assert update.status_code == 200, update.text
    assert update.json()["review_slugs"] == ["security", "tests"]


def test_ac003_battery_level_removido(target_repo):
    """AC-003: battery_level removido do model/schema/service/frontend (config out)."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    project = _project(owner, target_repo)

    config = client.get(f"/projects/{project['id']}/config", headers=hdr).json()
    assert "battery_level" not in config

    # model não tem mais o atributo
    from app.db.models import ProjectConfig

    assert not hasattr(ProjectConfig, "battery_level")
    assert not hasattr(ProjectConfig, "process_spec")


def test_ac004_review_battery_roda_so_selecionadas(fake_llm_ok, target_repo):
    """AC-004: review_battery roda apenas as revisões selecionadas pelo projeto."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    _seed(owner)
    project = _project(owner, target_repo)
    project_id = project["id"]

    client.put(f"/projects/{project_id}/config", json={"review_slugs": ["security"]}, headers=hdr)

    demand = _demand(owner, project_id)
    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert data["status"] == "reviewed"
    assert len(data["review_results"]) == 1
    assert data["review_results"][0]["slug"] == "security"


def test_ac005_config_expõe_e_atualiza_seleção(target_repo):
    """AC-005: GET/PUT /projects/{id}/config expõe e atualiza a seleção de revisões."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    _seed(owner)
    project = _project(owner, target_repo)
    project_id = project["id"]

    # GET reflete default
    get1 = client.get(f"/projects/{project_id}/config", headers=hdr).json()
    assert set(get1["review_slugs"]) == {
        "security",
        "performance",
        "correctness",
        "quality",
        "tests",
        "compat",
        "product",
        "design",
    }

    # PUT atualiza
    client.put(f"/projects/{project_id}/config", json={"review_slugs": ["compat"]}, headers=hdr)
    get2 = client.get(f"/projects/{project_id}/config", headers=hdr).json()
    assert get2["review_slugs"] == ["compat"]

def test_put_review_slugs_slug_invalido_422(target_repo):
    """Segurança/validação: PUT com slug desconhecido ou de outra empresa → 422."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    _seed(owner)
    project = _project(owner, target_repo)
    project_id = project["id"]

    resp = client.put(
        f"/projects/{project_id}/config",
        json={"review_slugs": ["security", "nao-existe"]},
        headers=hdr,
    )
    assert resp.status_code == 422, resp.text


def test_put_review_slugs_slug_de_outra_empresa_422(target_repo):
    """Validação: slug de outra empresa não pode ser selecionado."""
    owner_a = _owner(company="Acme")
    hdr_a = _auth_header(owner_a["access_token"])
    _seed(owner_a)
    project_a = _project(owner_a, target_repo)
    project_a_id = project_a["id"]

    owner_b = _owner(email="b@beta.com", company="Beta")
    hdr_b = _auth_header(owner_b["access_token"])
    _seed(owner_b)

    slugs_b = {rt["slug"] for rt in client.get("/review-types", headers=hdr_b).json()}
    assert "security" in slugs_b

    # projeto de A tentando selecionar slug que existe em A e em B é ok;
    # mas um slug só de B (custom) não existe em A → 422
    client.post(
        "/review-types",
        json={"slug": "custom", "name": "C", "description": "d", "prompt": "p", "blocking_severities": []},
        headers=hdr_b,
    )
    resp = client.put(
        f"/projects/{project_a_id}/config",
        json={"review_slugs": ["custom"]},
        headers=hdr_a,
    )
    assert resp.status_code == 422, resp.text


def test_config_review_slugs_vazio_significa_nenhuma(fake_llm_ok, target_repo):
    """[] é seleção explícita de nenhuma revisão (≠ default)."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    _seed(owner)
    project = _project(owner, target_repo)
    project_id = project["id"]

    client.put(f"/projects/{project_id}/config", json={"review_slugs": []}, headers=hdr)
    config = client.get(f"/projects/{project_id}/config", headers=hdr).json()
    assert config["review_slugs"] == []

    demand = _demand(owner, project_id, kind="docs")
    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["status"] == "reviewed"
    assert data["review_results"] == []


def test_review_battery_preserva_ordem_da_selecao(fake_llm_ok, target_repo):
    """AC-004: review_results seguem a ordem de review_slugs configurada."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    _seed(owner)
    project = _project(owner, target_repo)
    project_id = project["id"]

    client.put(
        f"/projects/{project_id}/config",
        json={"review_slugs": ["tests", "security", "quality"]},
        headers=hdr,
    )
    demand = _demand(owner, project_id)
    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert [r["slug"] for r in data["review_results"]] == ["tests", "security", "quality"]


def test_review_battery_ignora_revisao_disabled(fake_llm_ok, target_repo):
    """Revisão desabilitada é pulada mesmo se estiver em review_slugs."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    _seed(owner)
    client.put("/review-types/tests", json={"enabled": False}, headers=hdr)

    project = _project(owner, target_repo)
    project_id = project["id"]
    client.put(
        f"/projects/{project_id}/config",
        json={"review_slugs": ["security", "tests"]},
        headers=hdr,
    )
    demand = _demand(owner, project_id)
    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert [r["slug"] for r in data["review_results"]] == ["security"]
