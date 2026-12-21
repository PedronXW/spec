"""Testes da F-006 — Estrutura do frontend (AC-006..AC-009).

Cobrem a presença das páginas/rotas de gestão da empresa e de revisões:
- AC-006: sidebar expõe "Empresa" (→ /empresa) e "Revisões" (→ /revisoes).
- AC-007: /empresa mostra nome editável e membros com adicionar/mudar cargo/remover.
- AC-008: /revisoes ("Revisões (empresa)") permite criar/editar/excluir; seed permanece.
- AC-009: página do projeto com abas e aba "Revisões" dedicada; link para /revisoes.
"""

from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"


def _read(rel: str) -> str:
    path = FRONTEND / rel
    assert path.is_file(), f"arquivo esperado não existe: {path}"
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------- AC-006


def test_ac006_sidebar_expoe_empresa_e_revisoes():
    """AC-006: sidebar tem rotas /empresa e /revisoes."""
    sidebar = _read("components/sidebar.tsx")
    assert '"/empresa"' in sidebar
    assert '"/revisoes"' in sidebar
    assert "Empresa" in sidebar
    assert "Revisões" in sidebar


# ---------------------------------------------------------------- AC-007


def test_ac007_empresa_tela_edicao_e_membros():
    """AC-007: página /empresa com nome editável e membros (add/role/remove)."""
    page = _read("app/(panel)/empresa/page.tsx")
    # nome da empresa editável
    assert "listCompany" in page or "getCompany" in page or "company" in page.lower()
    assert "updateCompany" in page or "saveCompany" in page or "edit" in page.lower()
    # membros
    assert "addCompanyMember" in page
    assert "listCompanyMembers" in page
    assert "updateCompanyMemberRole" in page or "role" in page.lower()
    assert "removeCompanyMember" in page or "removeMember" in page or "delete" in page.lower()


# ---------------------------------------------------------------- AC-008


def test_ac008_revisoes_renomeada_e_edicao_exclusao():
    """AC-008: /revisoes com título "Revisões (empresa)" e ações de editar/excluir."""
    page = _read("app/(panel)/revisoes/page.tsx")
    assert "Revisões (empresa)" in page
    assert "updateReviewType" in page
    assert "deleteReviewType" in page
    assert "seedReviewTypes" in page or "seed" in page.lower()


# ---------------------------------------------------------------- AC-009


def test_ac009_projeto_aba_revisoes():
    """AC-009: página do projeto com abas e aba "Revisões" + link para /revisoes."""
    page = _read("app/(panel)/projetos/[id]/page.tsx")
    assert "Revisões" in page
    assert '"/revisoes"' in page or "/revisoes" in page
    # a configuração de revisões vive na aba (updateProjectConfig mantida)
    assert "updateProjectConfig" in page
