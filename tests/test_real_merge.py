"""Merge real quando o provider suporta; local/sem suporte simula 'auto'."""

import types

from app.services import review as module


def _demand():
    return types.SimpleNamespace(pr={"url": "https://github.com/o/r/pull/1"})


def test_auto_merge_uses_supported_provider(monkeypatch):
    class _Provider:
        def merge_pull_request(self, url):
            return {"merged": True}

    monkeypatch.setattr("app.repositories.external.git_ops.get_git_provider", lambda settings: _Provider())
    assert module._merge_pr(_demand()) == "merged"


def test_auto_merge_falls_back_when_unsupported(monkeypatch):
    class _Provider:
        pass

    monkeypatch.setattr("app.repositories.external.git_ops.get_git_provider", lambda settings: _Provider())
    assert module._merge_pr(_demand()) == "auto"


def test_auto_merge_falls_back_on_error(monkeypatch):
    class _Provider:
        def merge_pull_request(self, url):
            raise RuntimeError("boom")

    monkeypatch.setattr("app.repositories.external.git_ops.get_git_provider", lambda settings: _Provider())
    assert module._merge_pr(_demand()) == "auto"
