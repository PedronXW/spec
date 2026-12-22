"""Nó verify — compila a implementação e executa os testes por AC."""

from __future__ import annotations

import os
import subprocess
import sys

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


def _run_pytest(tmp: str, paths: list[str]) -> tuple[bool, str]:
    env = {
        **os.environ,
        "PYTHONPATH": tmp,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *paths],
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=PYTEST_TIMEOUT,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return False, "timeout ao executar pytest"
    output = ((proc.stdout or "") + (proc.stderr or "")).strip()
    return proc.returncode == 0, output[-800:]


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

        for ac_id, test_files in by_ac.items():
            if ac_id not in ac_ids:
                results.append(
                    {"ac_id": ac_id, "status": "fail", "detail": "ac_id não corresponde a nenhum AC"}
                )
                continue
            paths = [str(f["path"]) for f in test_files]
            ok, detail = _run_pytest(tmp, paths)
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
