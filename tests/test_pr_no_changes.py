"""PR sem mudanças deve falhar (não gerar PR vazio)."""

import base64
import subprocess
from pathlib import Path

import pytest

from app.config import Settings
from app.repositories.external.git_ops import GitHubGitProvider, LocalGitProvider


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.email=t@l", "-c", "user.name=t", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


def test_local_provider_rejects_unchanged_files(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "a.py").write_text("X = 1\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "i")

    provider = LocalGitProvider()
    with pytest.raises(RuntimeError):
        provider.commit_and_open_pr(
            repo_url=str(tmp_path),
            branch="demand/x",
            files=[{"path": "a.py", "content": "X = 1\n"}],
            title="t",
            body="b",
        )


class _Content:
    def __init__(self, text: str) -> None:
        self.content = base64.b64encode(text.encode()).decode()
        self.sha = "sha"


class _Repo:
    default_branch = "main"

    def get_contents(self, path, ref=None):
        return _Content("X = 1\n")

    def create_git_ref(self, *args, **kwargs):
        raise AssertionError("não deveria criar branch sem mudança")


class _Github:
    def get_repo(self, name):
        return _Repo()


def test_github_provider_rejects_unchanged_files():
    provider = GitHubGitProvider(Settings(_env_file=None, github_token="t"))
    provider._client = lambda: _Github()  # type: ignore[method-assign]

    with pytest.raises(RuntimeError):
        provider.commit_and_open_pr(
            repo_url="https://github.com/o/r",
            branch="demand/x",
            files=[{"path": "a.py", "content": "X = 1\n"}],
            title="t",
            body="b",
        )
