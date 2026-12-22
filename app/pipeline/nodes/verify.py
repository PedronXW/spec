"""Nó verify — compila a implementação e executa os testes por AC."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from app.config.settings import get_settings
from app.db.session import SessionLocal
from app.domain.enums import DemandStatus
from app.integrations.telemetry import get_tracer
from app.pipeline.persistence import persist_status
from app.pipeline.state import PipelineState
from app.repositories.project import ProjectRepository
from app.runner.sandbox import LocalSandboxProvider

PYTEST_TIMEOUT = 120


def _repo_url(state: PipelineState) -> str | None:
    with SessionLocal() as db:
        project = ProjectRepository(db).get_by_id(state.project_id)
        return project.repo_url if project else None


def _compile_errors(files: list[dict]) -> list[str]:
    errors: list[str] = []
    for change in files:
        path = change.get("path", "")
        if not path.endswith(".py"):
            continue
        try:
            compile(change.get("content", ""), path, "exec")
        except (SyntaxError, ValueError, TypeError) as exc:
            errors.append(f"{path}: {exc}")
    return errors


def _clone(repo_url: str, dest: str) -> tuple[bool, str]:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        proc = subprocess.run(
            ["git", "clone", "--depth", "1", "--", repo_url, dest],
            capture_output=True,
            text=True,
            timeout=60,
            stdin=subprocess.DEVNULL,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return False, "timeout ao clonar repositório"
    if proc.returncode != 0:
        return False, (proc.stderr or "falha ao clonar repositório").strip()[-500:]
    return True, ""


def _prepare_venv(tmp: str, install_target: bool = False) -> tuple[str, bool, str]:
    """Cria venv isolada; instala o alvo apenas se habilitado; fallback seguro."""
    python = Path(tmp) / ".venv" / "bin" / "python"
    ready = Path(tmp) / ".venv" / ".dp-ready"
    if ready.exists():
        return str(python), True, ""

    env = {**os.environ, "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
    try:
        create = subprocess.run(
            [sys.executable, "-m", "venv", "--system-site-packages", str(Path(tmp) / ".venv")],
            capture_output=True,
            text=True,
            timeout=90,
            env=env,
        )
        if create.returncode != 0:
            raise RuntimeError((create.stderr or "falha ao criar venv").strip()[-300:])

        if install_target:
            install = subprocess.run(
                [str(python), "-m", "pip", "install", "--quiet", "--no-input", "-e", "."],
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=180,
                env=env,
            )
            if install.returncode != 0:
                raise RuntimeError((install.stderr or "falha no pip install").strip()[-300:])

        check = subprocess.run(
            [str(python), "-c", "import pytest"],
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )
        if check.returncode != 0:
            raise RuntimeError("pytest indisponível na venv")

        ready.parent.mkdir(parents=True, exist_ok=True)
        ready.write_text("ok")
        return str(python), True, ""
    except Exception as exc:  # noqa: BLE001 — isolamento é best-effort
        return sys.executable, False, f"fallback: {type(exc).__name__}: {exc}"[:300]


def _run_pytest(
    tmp: str,
    paths: list[str],
    prepared: tuple[str, bool, str] | None = None,
) -> tuple[bool, str]:
    python, used_venv, note = prepared or _prepare_venv(tmp)
    env = {
        **os.environ,
        "PYTHONPATH": tmp,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    try:
        proc = subprocess.run(
            [python, "-m", "pytest", "-q", "-p", "no:cacheprovider", *paths],
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=PYTEST_TIMEOUT,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return False, "timeout ao executar pytest"
    output = ((proc.stdout or "") + (proc.stderr or "")).strip()[-800:]
    suffix = "[venv]" if used_venv else f"[{note}]"
    return proc.returncode == 0, f"{output}\n{suffix}".strip()


def _fail_all(ac_ids: set[str], detail: str) -> list[dict]:
    return [
        {"ac_id": ac_id, "status": "fail", "detail": detail}
        for ac_id in (sorted(ac_ids) or ["AC-001"])
    ]


def _build_results(state: PipelineState) -> list[dict]:
    ac_ids = {ac["id"] for ac in state.acceptance_criteria}
    impl = (state.implementation or {}).get("files", [])
    files = (state.tests or {}).get("files", [])

    merged: dict[str, dict] = {}
    conflicts: set[str] = set()
    for change in [*impl, *files]:
        path = str(change.get("path", ""))
        existing = merged.get(path)
        if existing is not None and existing.get("content") != change.get("content"):
            conflicts.add(path)
        merged[path] = change
    if conflicts:
        return _fail_all(ac_ids, f"caminhos duplicados com conteúdo divergente: {sorted(conflicts)}")

    impl_errors = _compile_errors(impl)
    if impl_errors:
        return _fail_all(ac_ids, "implementação inválida: " + "; ".join(impl_errors))

    by_ac: dict[str, list[dict]] = {}
    for f in files:
        by_ac.setdefault(str(f.get("ac_id", "")), []).append(f)

    repo_url = _repo_url(state)
    provider = LocalSandboxProvider()
    results: list[dict] = []
    with provider.prepare() as tmp:
        if repo_url:
            ok, error = _clone(repo_url, tmp)
            if not ok:
                return _fail_all(ac_ids, f"falha ao clonar repositório: {error}")
        provider.apply(list(merged.values()))

        prepared = _prepare_venv(tmp, get_settings().verify_install_target)
        for ac_id, test_files in by_ac.items():
            if ac_id not in ac_ids:
                results.append(
                    {"ac_id": ac_id, "status": "fail", "detail": "ac_id não corresponde a nenhum AC"}
                )
                continue
            paths = [str(f["path"]) for f in test_files]
            ok, detail = _run_pytest(tmp, paths, prepared=prepared)
            results.append(
                {
                    "ac_id": ac_id,
                    "status": "ok" if ok else "fail",
                    "detail": "pytest ok" if ok else (detail or "pytest falhou"),
                }
            )
        for ac_id in ac_ids - set(by_ac):
            results.append({"ac_id": ac_id, "status": "fail", "detail": "sem teste associado"})
    return results


def verify(state: PipelineState) -> PipelineState:
    with get_tracer().start_as_current_span("verify"):
        results = _build_results(state)
        all_ok = all(r["status"] == "ok" for r in results) and len(results) >= 1
        status = DemandStatus.verified.value if all_ok else DemandStatus.verified_failed.value
        persist_status(state.demand_id, status, test_results=results)
        return state.model_copy(update={"test_results": results, "status": status})
