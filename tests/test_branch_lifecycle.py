"""Ciclo de vida de branches: auto-delete, merge/reject e cleanup."""

import subprocess
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.repositories.external.git_ops import GitHubGitProvider, LocalGitProvider

client = TestClient(app)


class _Ref:
    def __init__(self, missing=False):
        self.missing = missing
        self.deleted = False

    def delete(self):
        if self.missing:
            raise RuntimeError("404")
        self.deleted = True


class _Pull:
    def __init__(self, ref="demand/x", merged=True):
        self.head = SimpleNamespace(ref=ref)
        self.state = "open"
        self.merged = merged

    def merge(self, **kwargs):
        return SimpleNamespace(merged=self.merged, message="ok")

    def edit(self, **kwargs):
        self.state = kwargs.get("state", self.state)


class _Repo:
    default_branch = "main"
    html_url = "https://github.com/o/r"

    def __init__(self, branches=None, open_heads=None):
        self.refs = {}
        self.branches = branches or ["main", "demand/x"]
        self.open_heads = open_heads if open_heads is not None else ["demand/x"]
        self.pull = _Pull()
        self.edit_calls = []

    def edit(self, **kwargs):
        self.edit_calls.append(kwargs)

    def get_pull(self, number):
        return self.pull

    def get_git_ref(self, name):
        ref = self.refs.setdefault(name, _Ref())
        return ref

    def get_branches(self):
        return [SimpleNamespace(name=name) for name in self.branches]

    def get_pulls(self, state="open"):
        return [SimpleNamespace(head=SimpleNamespace(ref=ref)) for ref in self.open_heads]


class _Github:
    def __init__(self, repo):
        self.repo = repo

    def get_user(self):
        return SimpleNamespace(create_repo=lambda **kwargs: self.repo)

    def get_repo(self, name):
        return self.repo


def _provider(repo):
    provider = GitHubGitProvider(Settings(_env_file=None, github_token="t"))
    provider._client = lambda: _Github(repo)
    return provider


def test_create_repository_enables_auto_delete():
    repo = _Repo()
    provider = _provider(repo)

    provider.create_repository("r")

    assert {"delete_branch_on_merge": True} in repo.edit_calls


def test_merge_deletes_head_branch():
    repo = _Repo()
    provider = _provider(repo)

    result = provider.merge_pull_request("https://github.com/o/r/pull/1")

    assert result["merged"] is True
    assert result["branch_deleted"] is True
    assert repo.refs["heads/demand/x"].deleted is True


def test_invalid_pr_urls_raise():
    provider = _provider(_Repo())

    with pytest.raises(ValueError):
        provider.merge_pull_request("not-a-pr")
    with pytest.raises(ValueError):
        provider.close_pull_request("not-a-pr")


def test_merge_failure_does_not_delete_branch():
    repo = _Repo()
    repo.pull = _Pull(merged=False)
    provider = _provider(repo)

    result = provider.merge_pull_request("https://github.com/o/r/pull/1")

    assert result["merged"] is False
    assert result["branch_deleted"] is False
    assert repo.refs.get("heads/demand/x") is None


def test_close_pull_request_closes_and_deletes():
    repo = _Repo()
    provider = _provider(repo)

    result = provider.close_pull_request("https://github.com/o/r/pull/1")

    assert result["closed"] is True
    assert result["branch_deleted"] is True
    assert repo.pull.state == "closed"
    assert repo.refs["heads/demand/x"].deleted is True


def test_delete_branch_ignores_missing():
    repo = _Repo()
    repo.get_git_ref = lambda name: _Ref(missing=True)
    provider = _provider(repo)

    assert provider.delete_branch("https://github.com/o/r", "demand/x") is False


def test_cleanup_keeps_protected_and_open_branches():
    repo = _Repo(branches=["main", "keep", "demand/x", "old"], open_heads=["demand/x"])
    provider = _provider(repo)

    report = provider.cleanup_branches("https://github.com/o/r", keep={"keep"})

    assert report["deleted"] == ["old"]
    assert set(report["kept"]) == {"main", "keep", "demand/x"}
    assert repo.refs["heads/old"].deleted is True
    assert "heads/keep" not in repo.refs


def test_cleanup_dry_run_does_not_delete():
    repo = _Repo(branches=["main", "old"], open_heads=[])
    provider = _provider(repo)

    report = provider.cleanup_branches("https://github.com/o/r", dry_run=True)

    assert report["deleted"] == ["old"]
    assert "heads/old" not in repo.refs


def test_local_delete_branch(tmp_path):
    def git(*args):
        subprocess.run(
            ["git", "-c", "user.email=t@l", "-c", "user.name=t", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    git("init", "-q", "-b", "main")
    (tmp_path / "a.txt").write_text("x")
    git("add", "-A")
    git("commit", "-qm", "i")
    git("checkout", "-q", "-b", "demand/x")

    provider = LocalGitProvider()
    assert provider.delete_branch(str(tmp_path), "demand/x") is True
    branches = subprocess.run(
        ["git", "branch", "--format=%(refname:short)"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert "demand/x" not in branches


def test_local_close_is_noop():
    assert LocalGitProvider().close_pull_request("local://x") == {
        "closed": False,
        "branch_deleted": False,
    }


def test_local_delete_missing_branch(tmp_path):
    def git(*args):
        subprocess.run(
            ["git", "-c", "user.email=t@l", "-c", "user.name=t", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    git("init", "-q", "-b", "main")
    (tmp_path / "a.txt").write_text("x")
    git("add", "-A")
    git("commit", "-qm", "i")

    provider = LocalGitProvider()
    assert provider.delete_branch(str(tmp_path), "does-not-exist") is False


def test_local_cleanup_branches(tmp_path):
    def git(*args):
        subprocess.run(
            ["git", "-c", "user.email=t@l", "-c", "user.name=t", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    git("init", "-q", "-b", "main")
    (tmp_path / "a.txt").write_text("x")
    git("add", "-A")
    git("commit", "-qm", "i")
    git("branch", "keep")
    git("branch", "demand/x")
    git("branch", "old")

    provider = LocalGitProvider()
    report = provider.cleanup_branches(
        str(tmp_path), keep={"keep", "demand/x"}, dry_run=False
    )
    assert report["deleted"] == ["old"]
    assert set(report["kept"]) >= {"main", "keep", "demand/x"}

    git("branch", "old2")
    dry = provider.cleanup_branches(str(tmp_path), dry_run=True)
    assert "old2" in dry["deleted"]
    remaining = subprocess.run(
        ["git", "branch", "--format=%(refname:short)"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert "old2" in remaining


def test_reject_closes_pr(monkeypatch):
    reg = client.post(
        "/auth/register",
        json={"email": "branch@acme.com", "password": "Str0ngPass!x", "company_name": "Acme"},
    ).json()
    hdr = {"Authorization": f"Bearer {reg['access_token']}"}
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=hdr,
    ).json()
    demand = client.post(
        "/demands",
        json={"title": "t", "description": "d", "project_id": project["id"]},
        headers=hdr,
    ).json()

    from app.db.session import SessionLocal
    from app.repositories.demand import DemandRepository

    with SessionLocal() as db:
        row = DemandRepository(db).get_by_id(demand["id"])
        row.status = "in_review"
        row.pr = {"url": "https://github.com/o/r/pull/1", "branch": "demand/x"}
        db.commit()

    calls = []

    class _FakeProvider:
        def close_pull_request(self, url):
            calls.append(url)
            return {"closed": True}

    monkeypatch.setattr("app.repositories.external.git_ops.get_git_provider", lambda settings: _FakeProvider())

    resp = client.post(
        f"/demands/{demand['id']}/review/reject",
        json={"feedback": "x"},
        headers=hdr,
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "rejected"
    assert calls == ["https://github.com/o/r/pull/1"]
