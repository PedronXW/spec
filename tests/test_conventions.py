"""Convenções globais: política de idioma e seções canônicas."""

from app.pipeline.conventions import (
    DEFAULT_ARTIFACT_LANGUAGE,
    canonical_sections,
    language_policy,
    resolve_language,
)


def test_default_language_is_english():
    assert DEFAULT_ARTIFACT_LANGUAGE == "en"
    assert resolve_language({}) == "en"
    assert resolve_language({"artifact_language": "pt"}) == "pt"


def test_language_policy_requires_english_and_verbatim_user_text():
    policy = language_policy("en")
    assert "in English" in policy
    assert "Never translate text supplied by the user" in policy


def test_canonical_sections_for_docs():
    assert "introduction" in canonical_sections("README.md")
    assert "context" in canonical_sections("docs/adr/README.md")
    assert canonical_sections("app/models.py") == []
