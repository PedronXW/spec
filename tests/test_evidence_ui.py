"""F-043: contrato da Evidence UI."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "frontend" / "app" / "(panel)" / "projetos" / "[id]" / "evidencias" / "page.tsx"
ENDPOINTS = ROOT / "frontend" / "lib" / "api" / "endpoints.ts"
TYPES = ROOT / "frontend" / "lib" / "types.ts"
PROJECTS = ROOT / "frontend" / "app" / "(panel)" / "projetos" / "page.tsx"


def test_page_fetches_data():
    text = PAGE.read_text(encoding="utf-8")
    assert "listEvents" in text
    assert "getRunEvidence" in text


def test_page_renders_sections():
    text = PAGE.read_text(encoding="utf-8")
    assert "Evidence pack" in text
    assert "Artefatos" in text
    assert "Achados" in text
    assert "verdict" in text


def test_endpoints_types_and_link():
    endpoints = ENDPOINTS.read_text(encoding="utf-8")
    assert "/projects/${projectId}/events" in endpoints
    assert "/runs/${encodeURIComponent(runId)}/evidence" in endpoints
    types = TYPES.read_text(encoding="utf-8")
    assert "interface EvidencePack" in types
    assert "interface EventOut" in types
    projects = PROJECTS.read_text(encoding="utf-8")
    assert "/evidencias" in projects
