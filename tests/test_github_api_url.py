"""AC-003: provider GitHub respeita GITHUB_API_URL."""

import types

import github

from app.config import Settings
from app.repositories.external.git_ops import GitHubGitProvider, _repo_name_from_url


class _FakeGithub:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs


def test_github_provider_uses_api_url(monkeypatch):
    monkeypatch.setattr(github, "Github", _FakeGithub)
    settings = Settings(
        _env_file=None,
        github_token="token",
        github_api_url="https://ghe.example/api/v3",
    )

    client = GitHubGitProvider(settings)._client()

    assert client.kwargs["base_url"] == "https://ghe.example/api/v3"


def test_repo_name_from_ghe_url():
    assert _repo_name_from_url("https://ghe.example/owner/repo") == "owner/repo"


def test_merge_accepts_ghe_url(monkeypatch):
    class _Pull:
        def merge(self, **kwargs):
            return types.SimpleNamespace(merged=True, message="ok")

    class _Repo:
        def get_pull(self, number):
            return _Pull()

    class _Client:
        def get_repo(self, name):
            return _Repo()

    provider = GitHubGitProvider(Settings(_env_file=None))
    provider._client = lambda: _Client()  # type: ignore[method-assign]

    assert provider.merge_pull_request("https://ghe.example/o/r/pull/7")["merged"] is True
