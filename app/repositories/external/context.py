"""Contexto de código do repo-alvo (árvore + trechos) para o implement."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from app.repositories.external.repo_scanner import ScanError, _validate_repo_url

TEXT_SUFFIXES = {
    ".py", ".md", ".toml", ".yaml", ".yml", ".json", ".txt", ".cfg", ".ini",
    ".sh", ".sql", ".html", ".css", ".js", ".ts",
}
SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache",
    ".pytest_cache", "dist", "build",
}
HEAD_BYTES = 8192


def _is_text(path: Path) -> bool:
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return False
    try:
        with path.open("rb") as handle:
            head = handle.read(HEAD_BYTES)
    except OSError:
        return False
    return b"\x00" not in head


def _collect_files(root: Path, max_files: int) -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if len(files) >= max_files:
                return files
            path = Path(dirpath) / name
            if _is_text(path):
                files.append(path)
    return files


def _gather(root: Path, max_files: int, max_chars: int) -> str:
    tree: list[str] = []
    contents: list[str] = []
    used = 0
    for path in _collect_files(root, max_files):
        rel = path.relative_to(root).as_posix()
        tree.append(rel)
        remaining = max_chars - used
        if remaining <= 0:
            break
        try:
            with path.open("r", errors="ignore") as handle:
                text = handle.read(remaining)
        except OSError:
            continue
        contents.append(f"### {rel}\n{text}")
        used += len(text)

    header = "ARQUIVOS:\n" + "\n".join(tree) + "\n\nCONTEÚDO:\n"
    return (header + "\n".join(contents))[:max_chars]


def build_repo_context(
    repo_url: str | None,
    max_files: int = 40,
    max_chars: int = 12000,
) -> str:
    """Retorna contexto limitado do repo; string vazia se inválido/indisponível."""
    if not repo_url:
        return ""
    try:
        _validate_repo_url(repo_url)
    except ScanError:
        return ""

    local = Path(repo_url)
    if local.is_dir():
        return _gather(local.resolve(), max_files, max_chars)

    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        with tempfile.TemporaryDirectory(prefix="dp-ctx-") as tmp:
            dest = Path(tmp) / "repo"
            proc = subprocess.run(
                ["git", "clone", "--depth", "1", "--", repo_url, str(dest)],
                capture_output=True,
                text=True,
                timeout=60,
                stdin=subprocess.DEVNULL,
                env=env,
            )
            if proc.returncode != 0:
                return ""
            return _gather(dest, max_files, max_chars)
    except Exception:  # noqa: BLE001 — contexto é best-effort
        return ""


def _read_files(root: Path, max_files: int) -> dict[str, str]:
    result: dict[str, str] = {}
    for path in _collect_files(root, max_files):
        try:
            result[path.relative_to(root).as_posix()] = path.read_text(errors="ignore")
        except OSError:
            continue
    return result


def load_repo_files(repo_url: str | None, max_files: int = 200) -> dict[str, str]:
    """Mapa caminho→conteúdo do repo; vazio se inválido/indisponível."""
    if not repo_url:
        return {}
    try:
        _validate_repo_url(repo_url)
    except ScanError:
        return {}

    local = Path(repo_url)
    if local.is_dir():
        return _read_files(local.resolve(), max_files)

    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        with tempfile.TemporaryDirectory(prefix="dp-files-") as tmp:
            dest = Path(tmp) / "repo"
            proc = subprocess.run(
                ["git", "clone", "--depth", "1", "--", repo_url, str(dest)],
                capture_output=True,
                text=True,
                timeout=60,
                stdin=subprocess.DEVNULL,
                env=env,
            )
            if proc.returncode != 0:
                return {}
            return _read_files(dest, max_files)
    except Exception:  # noqa: BLE001 — best-effort
        return {}
