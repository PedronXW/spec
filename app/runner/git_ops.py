"""git_ops — abstração de git/GitHub (branch/commit/PR)."""

import base64
import re
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path
from urllib.parse import urlsplit

from app.config.settings import Settings


class GitProvider(ABC):
    """Interface de git ops: commit de arquivos numa branch + abrir PR."""

    @abstractmethod
    def commit_and_open_pr(
        self,
        repo_url: str,
        branch: str,
        files: list[dict],
        title: str,
        body: str,
    ) -> dict:
        """Aplica arquivos, commita numa branch e abre PR. Retorna {branch, url}."""

    def create_repository(self, name: str, description: str = "", private: bool = True) -> str:
        """Cria um repositório remoto. Retorna a URL do repo."""
        raise NotImplementedError("create_repository não suportado por este provider")

    def merge_pull_request(self, pr_url: str) -> dict:
        """Faz merge de um PR. Retorna {merged, message}."""
        raise NotImplementedError("merge_pull_request não suportado por este provider")

    def close_pull_request(self, pr_url: str) -> dict:
        """Fecha um PR e apaga a branch de origem."""
        raise NotImplementedError("close_pull_request não suportado por este provider")

    def delete_branch(self, repo_url: str, branch: str) -> bool:
        """Apaga uma branch remota/local."""
        raise NotImplementedError("delete_branch não suportado por este provider")

    def cleanup_branches(
        self,
        repo_url: str,
        keep: set[str] | None = None,
        dry_run: bool = False,
    ) -> dict:
        """Remove branches sem PR aberto, preservando `keep` e a default."""
        raise NotImplementedError("cleanup_branches não suportado por este provider")


class LocalGitProvider(GitProvider):
    """Provider local: opera num repo git real do filesystem (sem rede)."""

    def __init__(self, user_email: str = "demand-pipeline@local", user_name: str = "Demand Pipeline") -> None:
        self._user_email = user_email
        self._user_name = user_name

    def commit_and_open_pr(
        self,
        repo_url: str,
        branch: str,
        files: list[dict],
        title: str,
        body: str,
    ) -> dict:
        base = Path(repo_url).resolve()
        if not (base / ".git").is_dir():
            raise ValueError(f"repo local não é um git repo: {repo_url}")

        # default branch (main/master) — base estável para toda branch de demanda
        default = self._default_branch(base)
        self._run(["git", "checkout", "-q", default], base)

        changed = False
        for change in files:
            current = (base / change["path"]).resolve()
            if not current.is_file() or current.read_text(encoding="utf-8") != change["content"]:
                changed = True
                break
        if not changed:
            raise RuntimeError("nenhuma mudança em relação ao branch default")

        if self._exists(["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], base):
            # re-run da mesma demanda: reseta a branch para a default (força atualização)
            self._run(["git", "checkout", "-q", branch], base)
            self._run(["git", "reset", "-q", "--hard", default], base)
        else:
            self._run(["git", "checkout", "-q", "-b", branch], base)

        written: list[str] = []
        for change in files:
            raw = change["path"]
            candidate = Path(raw)
            if candidate.is_absolute() or ".." in candidate.parts:
                raise ValueError(f"caminho fora do repo: {raw}")
            target = (base / raw).resolve()
            if not target.is_relative_to(base):
                raise ValueError(f"caminho fora do repo: {raw}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(change["content"], encoding="utf-8")
            written.append(raw)

        self._run(["git", "add", "--", *written], base)
        self._run(
            [
                "git",
                "-c", f"user.email={self._user_email}",
                "-c", f"user.name={self._user_name}",
                "commit",
                "-qm", title,
            ],
            base,
        )

        return {"branch": branch, "url": f"local://{branch}"}

    def delete_branch(self, repo_url: str, branch: str) -> bool:
        base = Path(repo_url).resolve()
        if not self._exists(
            ["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], base
        ):
            return False
        current = self._run(["git", "branch", "--show-current"], base).strip()
        if current == branch:
            self._run(["git", "checkout", "-q", self._default_branch(base)], base)
        self._run(["git", "branch", "-D", branch], base)
        return True

    def close_pull_request(self, pr_url: str) -> dict:
        return {"closed": False, "branch_deleted": False}

    def cleanup_branches(
        self,
        repo_url: str,
        keep: set[str] | None = None,
        dry_run: bool = False,
    ) -> dict:
        base = Path(repo_url).resolve()
        protected = {"main", "master", self._default_branch(base), *(keep or set())}
        branches = self._run(
            ["git", "branch", "--format=%(refname:short)"], base
        ).split()
        report: dict[str, list[str]] = {"deleted": [], "kept": []}
        for name in branches:
            if name in protected:
                report["kept"].append(name)
            elif dry_run:
                report["deleted"].append(name)
            elif self.delete_branch(repo_url, name):
                report["deleted"].append(name)
            else:
                report["kept"].append(name)
        return report

    @staticmethod
    def _default_branch(base: Path) -> str:
        """Detecta a default branch local (main → master → atual)."""
        for candidate in ("main", "master"):
            if LocalGitProvider._exists(["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{candidate}"], base):
                return candidate
        current = LocalGitProvider._run(["git", "branch", "--show-current"], base).strip()
        return current or "main"

    @staticmethod
    def _run(cmd: list[str], cwd: Path) -> str:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or "git falhou")
        return proc.stdout

    @staticmethod
    def _exists(cmd: list[str], cwd: Path) -> bool:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        return proc.returncode == 0


class GitHubGitProvider(GitProvider):
    """Provider GitHub via PyGithub (usa token do settings)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _client(self):
        if not self._settings.github_token:
            raise RuntimeError("github_token não configurado")
        from github import Github

        return Github(self._settings.github_token, base_url=self._settings.github_api_url)

    def github_username(self) -> str:
        return self._client().get_user().login

    def create_repository(self, name: str, description: str = "", private: bool = True) -> str:
        """Cria um repositório no GitHub (privado por default). Retorna a URL."""
        client = self._client()
        user = client.get_user()
        repo = user.create_repo(name=name, description=description, private=private, auto_init=True)
        try:
            repo.edit(delete_branch_on_merge=True)
        except Exception:  # noqa: BLE001 — sem permissão de admin; não falha a criação
            pass
        return repo.html_url

    def commit_and_open_pr(
        self,
        repo_url: str,
        branch: str,
        files: list[dict],
        title: str,
        body: str,
    ) -> dict:
        g = self._client()
        repo_name = _repo_name_from_url(repo_url)
        repo = g.get_repo(repo_name)

        changed = False
        for change in files:
            try:
                current = repo.get_contents(change["path"], ref=repo.default_branch)
                content = current.content  # type: ignore[union-attr]
                decoded = base64.b64decode(content).decode("utf-8")
            except Exception:  # noqa: BLE001 — arquivo novo
                decoded = None
            if decoded != change["content"]:
                changed = True
                break
        if not changed:
            raise RuntimeError("nenhuma mudança em relação ao branch default")

        # branch a partir de default (cria se não existir)
        base_branch = repo.get_branch(repo.default_branch)
        try:
            repo.create_git_ref(f"refs/heads/{branch}", base_branch.commit.sha)
        except Exception:  # noqa: BLE001 — branch já existe
            pass

        # cria/atualiza arquivos na branch
        for change in files:
            try:
                contents = repo.get_contents(change["path"], ref=branch)
                sha = contents.sha  # type: ignore[union-attr]
                repo.update_file(
                    path=change["path"],
                    message=f"{title}: {change['path']}",
                    content=change["content"].encode("utf-8"),
                    sha=sha,
                    branch=branch,
                )
            except Exception:  # noqa: BLE001 — arquivo novo
                repo.create_file(
                    path=change["path"],
                    message=f"{title}: {change['path']}",
                    content=change["content"].encode("utf-8"),
                    branch=branch,
                )

        pr = repo.create_pull(title=title, body=body, head=branch, base=repo.default_branch)
        return {"branch": branch, "url": pr.html_url}

    def merge_pull_request(self, pr_url: str) -> dict:
        """Faz merge (squash) de um PR e apaga a branch head."""
        match = re.search(r"https?://[^/]+/([^/]+)/([^/]+)/pull/(\d+)", pr_url)
        if match is None:
            raise ValueError(f"url de PR inválida: {pr_url}")
        owner, name, number = match.group(1), match.group(2), int(match.group(3))
        repo = self._client().get_repo(f"{owner}/{name}")
        pull = repo.get_pull(number)
        status = pull.merge(merge_method="squash")
        merged = bool(status.merged)
        head = getattr(pull, "head", None)
        branch = getattr(head, "ref", "")
        deleted = self._delete_ref(repo, branch) if merged and branch else False
        return {
            "merged": merged,
            "message": getattr(status, "message", ""),
            "branch_deleted": deleted,
        }

    @staticmethod
    def _delete_ref(repo, branch: str) -> bool:
        try:
            repo.get_git_ref(f"heads/{branch}").delete()
            return True
        except Exception:  # noqa: BLE001 — já apagada/404
            return False

    def delete_branch(self, repo_url: str, branch: str) -> bool:
        repo = self._client().get_repo(_repo_name_from_url(repo_url))
        return self._delete_ref(repo, branch)

    def close_pull_request(self, pr_url: str) -> dict:
        match = re.search(r"https?://[^/]+/([^/]+)/([^/]+)/pull/(\d+)", pr_url)
        if match is None:
            raise ValueError(f"url de PR inválida: {pr_url}")
        owner, name, number = match.group(1), match.group(2), int(match.group(3))
        repo = self._client().get_repo(f"{owner}/{name}")
        pull = repo.get_pull(number)
        pull.edit(state="closed")
        deleted = self._delete_ref(repo, pull.head.ref)
        return {"closed": True, "branch_deleted": deleted}

    def cleanup_branches(
        self,
        repo_url: str,
        keep: set[str] | None = None,
        dry_run: bool = False,
    ) -> dict:
        repo = self._client().get_repo(_repo_name_from_url(repo_url))
        protected = {repo.default_branch, *(keep or set())}
        open_heads = {pr.head.ref for pr in repo.get_pulls(state="open")}
        report: dict[str, list[str]] = {"deleted": [], "kept": []}
        for branch in repo.get_branches():
            name = branch.name
            if name in protected or name in open_heads:
                report["kept"].append(name)
            elif dry_run:
                report["deleted"].append(name)
            elif self._delete_ref(repo, name):
                report["deleted"].append(name)
            else:
                report["kept"].append(name)
        return report


def _repo_name_from_url(repo_url: str) -> str:
    """Extrai 'owner/repo' de url https/ssh (GitHub ou GHE)."""
    cleaned = repo_url.rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    if "://" in cleaned:
        parts = [p for p in urlsplit(cleaned).path.split("/") if p]
        if len(parts) >= 2:
            return "/".join(parts[-2:])
    if cleaned.startswith("git@") and ":" in cleaned:
        return cleaned.split("@", 1)[1].split(":", 1)[1].strip("/")
    for sep in ("github.com/", "git@github.com:"):
        if sep in cleaned:
            return cleaned.split(sep, 1)[1]
    raise ValueError(f"não foi possível extrair repo de: {repo_url}")


def get_git_provider(settings: Settings) -> GitProvider:
    """Factory do provider de git conforme settings.github_provider."""
    if settings.github_provider == "github":
        return GitHubGitProvider(settings)
    return LocalGitProvider()