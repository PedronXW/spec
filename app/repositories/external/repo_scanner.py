"""Scanner de patterns/estilos de um projeto-alvo."""

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from app.config import get_settings
from app.services.errors import ScanError

KEY_FILES = {"README.md", "ARCHITECTURE.md", "CONVENTIONS.md"}
KEY_DIRS = {"docs", ".spec"}

FRAMEWORK_MARKERS = {
    "python": {"pyproject.toml", "requirements.txt", "setup.py", "Pipfile"},
    "node": {"package.json", "yarn.lock", "package-lock.json"},
    "go": {"go.mod"},
    "rust": {"Cargo.toml"},
    "java": {"pom.xml", "build.gradle"},
}

CLONE_TIMEOUT_SECONDS = 60


@dataclass
class ScanResult:
    files: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    scanned_at: str = ""

    def to_dict(self) -> dict:
        return {
            "files": self.files,
            "metadata": self.metadata,
            "scanned_at": self.scanned_at,
        }


def _is_allowed_local_dir(path: str) -> bool:
    allowed = {p for p in get_settings().scan_allowed_local_dirs.split(",") if p}
    return any(Path(path).resolve().is_relative_to(Path(p).resolve()) for p in allowed)


def _validate_repo_url(repo_url: str) -> None:
    """Rejeita URLs perigosas (ext::, file://, -options, paths locais fora do allowlist)."""
    if not repo_url:
        raise ScanError("repo_url vazio")
    if repo_url.startswith("-"):
        raise ScanError("repo_url inválido")
    local = Path(repo_url)
    if local.is_dir():
        if not _is_allowed_local_dir(repo_url):
            raise ScanError("path local não permitido para scan")
        return
    if "://" in repo_url:
        scheme = repo_url.split("://", 1)[0]
        if scheme not in {"https", "ssh"}:
            raise ScanError("scheme de repo_url não permitido")
        if repo_url.startswith("ext::") or "ext::" in repo_url:
            raise ScanError("transport git ext:: não permitido")
        return
    if repo_url.startswith("git@"):
        return
    raise ScanError("repo_url deve ser https/ssh ou path local permitido")


def _detect_language(root: Path) -> str | None:
    for lang, markers in FRAMEWORK_MARKERS.items():
        if any((root / m).is_file() for m in markers):
            return lang
    return None


def _detect_python_framework(root: Path) -> str | None:
    pyproject = root / "pyproject.toml"
    if not pyproject.is_file():
        return None
    text = pyproject.read_text(errors="ignore")
    if "fastapi" in text:
        return "fastapi"
    if "django" in text:
        return "django"
    if "flask" in text:
        return "flask"
    return "python"


def _detect_node_framework(root: Path) -> str | None:
    pkg = root / "package.json"
    if not pkg.is_file():
        return None
    text = pkg.read_text(errors="ignore")
    if "nestjs" in text:
        return "nestjs"
    if "express" in text:
        return "express"
    return "node"


def _detect_framework(lang: str | None, root: Path) -> str | None:
    if lang == "python":
        return _detect_python_framework(root)
    if lang == "node":
        return _detect_node_framework(root)
    return None


def _key_files(root: Path, max_files: int = 500) -> list[str]:
    found: list[str] = []
    for name in KEY_FILES:
        if (root / name).is_file():
            found.append(name)
    for d in KEY_DIRS:
        target = root / d
        if target.is_dir():
            found.extend(
                str(p.relative_to(root))
                for p in sorted(target.rglob("*.md"))
                if p.is_file()
            )
            if len(found) >= max_files:
                break
    return found[:max_files]


def _clone_remote(repo_url: str, dest: Path) -> None:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        proc = subprocess.run(
            ["git", "clone", "--depth", "1", "--single-branch", "--", repo_url, str(dest)],
            capture_output=True,
            text=True,
            timeout=CLONE_TIMEOUT_SECONDS,
            stdin=subprocess.DEVNULL,
            env=env,
        )
    except subprocess.TimeoutExpired:
        raise ScanError("timeout ao clonar repo") from None
    if proc.returncode != 0:
        raise ScanError("falha ao clonar repo")


def scan_repo(repo_url: str) -> ScanResult:
    """Valida, clona (ou lê path local permitido) e escaneia o repo-alvo."""
    _validate_repo_url(repo_url)
    tmp_dir = None
    try:
        local = Path(repo_url)
        if local.is_dir():
            src = local
        else:
            tmp_dir = Path(tempfile.mkdtemp(prefix="dp-scan-"))
            _clone_remote(repo_url, tmp_dir)
            src = tmp_dir

        lang = _detect_language(src)
        framework = _detect_framework(lang, src)
        files = _key_files(src)

        pyproject = src / "pyproject.toml"
        has_pytest = (src / "pytest.ini").is_file()
        if pyproject.is_file():
            has_pytest = has_pytest or "pytest" in pyproject.read_text(errors="ignore")

        metadata = {
            "language": lang,
            "framework": framework,
            "has_pytest": has_pytest,
        }
        return ScanResult(
            files=files,
            metadata=metadata,
            scanned_at=datetime.now(UTC).isoformat(),
        )
    finally:
        if tmp_dir is not None and tmp_dir.is_dir():
            shutil.rmtree(tmp_dir, ignore_errors=True)


def default_project_config_types() -> dict:
    """Regras por tipo de demanda (ml/data não exigem review de produto/design)."""
    return {
        "dev": {"requires_product_design_review": True},
        "ml": {"requires_product_design_review": False},
        "data_engineering": {"requires_product_design_review": False},
    }


class RepoScannerRepository:
    def scan(self, repo_url: str) -> ScanResult:
        return scan_repo(repo_url)
