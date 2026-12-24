"""Nó verify — compila a implementação e executa os testes por AC."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tomllib
import uuid
from pathlib import Path

import yaml

from app.config.settings import get_settings
from app.db.session import SessionLocal
from app.domain.enums import DemandStatus
from app.integrations.telemetry import get_tracer
from app.pipeline.persistence import persist_status
from app.pipeline.state import PipelineState
from app.repositories.project import ProjectRepository
from app.runner.sandbox import DockerSandboxProvider, LocalSandboxProvider
from app.runner.services import (
    ServiceStack,
    build_target_image,
    smoke_target,
    validate_compose,
)

PYTEST_TIMEOUT = 120
MAX_REPAIR_ATTEMPTS = 8

_BLOCKED_ENV = {
    "JWT_SECRET",
    "GITHUB_TOKEN",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
    "DATABASE_URL",
    "REDIS_URL",
    "CELERY_BROKER_URL",
    "CELERY_RESULT_BACKEND",
}


def _safe_env() -> dict[str, str]:
    """Remove segredos do ambiente antes de executar código do alvo."""
    return {
        key: value
        for key, value in os.environ.items()
        if key not in _BLOCKED_ENV and not key.startswith(("AWS_", "LANGFUSE_"))
    }


def _repo_url(state: PipelineState) -> str | None:
    with SessionLocal() as db:
        project = ProjectRepository(db).get_by_id(state.project_id)
        return project.repo_url if project else None


def _validation_errors(files: list[dict]) -> list[str]:
    """Valida sintaxe/formato dos artefatos antes de executar testes."""
    errors: list[str] = []
    for change in files:
        path = str(change.get("path", ""))
        content = str(change.get("content", ""))
        try:
            if len(content) > 200_000:
                errors.append(f"{path}: conteúdo grande demais")
            elif path.endswith(".py"):
                compile(content, path, "exec")
            elif path.endswith(".toml"):
                tomllib.loads(content)
            elif path.endswith((".yaml", ".yml")):
                if content.count("&") > 50 or content.count("*") > 50:
                    errors.append(f"{path}: excesso de anchors/aliases YAML")
                else:
                    yaml.safe_load(content)
            elif Path(path).name.startswith("Dockerfile"):
                if not re.search(r"^\s*FROM\s+", content, re.IGNORECASE | re.MULTILINE):
                    errors.append(f"{path}: Dockerfile sem FROM")
        except Exception as exc:  # noqa: BLE001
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

    env = {**_safe_env(), "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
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
    coverage: bool = False,
) -> tuple[bool, str]:
    python, used_venv, note = prepared or _prepare_venv(tmp)
    env = {
        **_safe_env(),
        "PYTHONPATH": tmp,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    extra = ["--cov=app", "--cov-report=json:cov.json"] if coverage else []
    try:
        proc = subprocess.run(
            [python, "-m", "pytest", "-q", "-p", "no:cacheprovider", *extra, *paths],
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


def _run_suite(
    tmp: str,
    paths: list[str],
    settings,
    docker_provider,
    local_prepared: tuple[str, bool, str] | None,
    network: str | None = None,
    environment: dict[str, str] | None = None,
    coverage: bool = False,
) -> tuple[bool, str, tuple[str, bool, str] | None]:
    if settings.sandbox_provider == "docker" and docker_provider is not None:
        try:
            kwargs: dict = {"workdir": tmp}
            if network:
                kwargs["network"] = network
            if environment:
                kwargs["environment"] = environment
            ok, detail = docker_provider.run_pytest(paths, coverage=coverage, **kwargs)
            return ok, f"{detail}\n[docker]".strip(), local_prepared
        except Exception as exc:  # noqa: BLE001
            if not settings.sandbox_fallback_local:
                return (
                    False,
                    f"docker indisponível (fallback desabilitado): {type(exc).__name__}: {exc}",
                    local_prepared,
                )
            if local_prepared is None:
                local_prepared = _prepare_venv(tmp, settings.verify_install_target)
            ok, detail = _run_pytest(tmp, paths, prepared=local_prepared, coverage=coverage)
            return (
                ok,
                f"{detail}\n[docker fallback: {type(exc).__name__}]".strip(),
                local_prepared,
            )
    if local_prepared is None:
        local_prepared = _prepare_venv(tmp, settings.verify_install_target)
    ok, detail = _run_pytest(tmp, paths, prepared=local_prepared, coverage=coverage)
    return ok, detail, local_prepared


def _is_test_path(path: str) -> bool:
    posix = path.replace("\\", "/")
    name = posix.rsplit("/", 1)[-1]
    return (
        posix.startswith("tests/")
        or "/tests/" in posix
        or name.startswith("test_")
        or name.endswith("_test.py")
        or name == "conftest.py"
    )


def _changed_py_files(state: PipelineState) -> list[str]:
    """Arquivos Python de produção do alvo que a demanda propõe alterar."""
    files = [
        str(path)
        for path in state.target_files
        if str(path).endswith(".py") and not _is_test_path(str(path))
    ]
    scoped = [path for path in files if path.startswith("app/")]
    return scoped or files


def _file_content(state: PipelineState, path: str) -> str | None:
    for group in (state.implementation or {}, state.tests or {}):
        for change in group.get("files", []):
            if str(change.get("path", "")) == path:
                return str(change.get("content", ""))
    return None


def _has_statements(content: str) -> bool:
    import ast

    try:
        return bool(ast.parse(content).body)
    except Exception:  # noqa: BLE001
        return True


def _is_interface_module(content: str) -> bool:
    """True se o módulo só declara imports/classes de interface (sem lógica real)."""
    import ast

    try:
        tree = ast.parse(content)
    except Exception:  # noqa: BLE001
        return False

    def trivial(stmts) -> bool:
        for stmt in stmts:
            if isinstance(stmt, (ast.Pass, ast.AnnAssign)):
                continue
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
                continue
            if isinstance(stmt, ast.FunctionDef) and trivial(stmt.body):
                continue
            if isinstance(stmt, ast.Raise) and stmt.exc is not None:
                name = getattr(getattr(stmt.exc, "func", stmt.exc), "id", "")
                if name == "NotImplementedError":
                    continue
            return False
        return True

    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, ast.ClassDef) and trivial(node.body):
            continue
        return False
    return True


def _coverage_ok(
    tmp: str, state: PipelineState, minimum: float
) -> tuple[bool, str]:
    """Confere cobertura mínima (cov.json) dos arquivos alterados."""
    import json

    cov_path = Path(tmp) / "cov.json"
    if not cov_path.is_file():
        return False, "cov.json ausente: cobertura não relatada"
    try:
        report = json.loads(cov_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return False, f"cov.json inválido: {type(exc).__name__}"

    measured = {
        str(name).replace("\\", "/"): data
        for name, data in (report.get("files") or {}).items()
    }
    targets = [path for path in _changed_py_files(state) if path.endswith(".py")]
    if not targets:
        if state.target_files:
            return True, ""
        total = float((report.get("totals") or {}).get("percent_covered", 0.0))
        if total + 1e-9 >= minimum * 100:
            return True, ""
        return False, f"cobertura total {total:.1f}% < {minimum * 100:.0f}%"

    if not any(target.startswith("app/") for target in targets):
        # só medimos o pacote app/; alvos fora dele não são mensuráveis aqui
        return True, ""

    below: list[str] = []
    for target in targets:
        posix = target.replace("\\", "/")
        content = _file_content(state, target)
        if content is not None and (
            not _has_statements(content) or _is_interface_module(content)
        ):
            continue
        match = next(
            (data for name, data in measured.items() if name.endswith(posix)),
            None,
        )
        percent = (
            float((match.get("summary") or {}).get("percent_covered", 0.0))
            if match is not None
            else 0.0
        )
        if percent + 1e-9 < minimum * 100:
            below.append(f"{target} {percent:.1f}%")
    if below:
        return (
            False,
            f"cobertura insuficiente (mín {minimum * 100:.0f}%): " + ", ".join(sorted(below)),
        )
    return True, ""


def _fail_all(ac_ids: set[str], detail: str) -> list[dict]:
    return [
        {"ac_id": ac_id, "status": "fail", "detail": detail}
        for ac_id in (sorted(ac_ids) or ["AC-001"])
    ]


def _build_results(state: PipelineState, red_only: bool = False) -> list[dict]:
    from app.pipeline.seal import tests_hash

    if state.test_seal and tests_hash(state.tests) != state.test_seal:
        return _fail_all(
            {ac["id"] for ac in state.acceptance_criteria},
            "testes alterados após o selo",
        )

    ac_ids = {ac["id"] for ac in state.acceptance_criteria}
    impl = (state.implementation or {}).get("files", [])
    files = (state.tests or {}).get("files", [])

    if state.kind == "code" and (state.tests or {}).get("fallback"):
        return _fail_all(ac_ids, "testes fallback não são permitidos em demandas de código")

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

    impl_errors = _validation_errors(list(merged.values()))
    if impl_errors:
        return _fail_all(ac_ids, "implementação inválida: " + "; ".join(impl_errors))

    by_ac: dict[str, list[dict]] = {}
    for f in files:
        by_ac.setdefault(str(f.get("ac_id", "")), []).append(f)

    repo_url = _repo_url(state)
    provider = LocalSandboxProvider()
    with provider.prepare() as tmp:
        if repo_url:
            ok, error = _clone(repo_url, tmp)
            if not ok:
                return _fail_all(ac_ids, f"falha ao clonar repositório: {error}")
        provider.apply(list(merged.values()))

        settings = get_settings()
        use_docker = settings.sandbox_provider == "docker"
        coverage = (
            not red_only
            and use_docker
            and settings.verify_services
            and state.kind == "code"
            and (Path(tmp) / "app").is_dir()
            and settings.verify_min_coverage > 0
        )
        docker_provider = (
            DockerSandboxProvider(
                image=settings.sandbox_image,
                timeout=settings.sandbox_timeout,
                volumes_from=settings.sandbox_volumes_from,
            )
            if use_docker
            else None
        )
        local_prepared: tuple[str, bool, str] | None = None
        stack = None
        network = None
        service_env: dict[str, str] = {}
        image = None
        try:
            need_client = (
                settings.verify_build
                or settings.verify_services
                or settings.verify_smoke
            )
            if use_docker and docker_provider is not None and need_client:
                try:
                    client = docker_provider._docker()
                except Exception as exc:  # noqa: BLE001
                    return _fail_all(ac_ids, f"docker indisponível: {type(exc).__name__}")
                if settings.verify_build and not red_only:
                    ok, error = validate_compose(tmp)
                    if not ok:
                        return _fail_all(ac_ids, f"compose inválido: {error}")
                    image, error = build_target_image(
                        client, tmp, f"dp-target-{uuid.uuid4().hex[:8]}"
                    )
                    if error:
                        return _fail_all(ac_ids, error)
                if settings.verify_services or (settings.verify_smoke and image and not red_only):
                    try:
                        stack = ServiceStack(client).start()
                    except Exception as exc:  # noqa: BLE001
                        return _fail_all(
                            ac_ids, f"serviços indisponíveis: {type(exc).__name__}"
                        )
                    network = stack.network_name
                    service_env = dict(stack.env)
                service_env.setdefault(
                    "OLLAMA_BASE_URL", "http://host.docker.internal:11434"
                )

            e2e_paths = [
                str(f.get("path"))
                for f in files
                if f.get("test_kind") == "e2e"
            ]
            unit_paths = [
                str(f.get("path"))
                for f in files
                if f.get("test_kind") != "e2e"
            ]
            full_detail = ""
            if unit_paths or not e2e_paths:
                full_ok, full_detail, _ = _run_suite(
                    tmp,
                    unit_paths,
                    settings,
                    docker_provider,
                    local_prepared,
                    network=network,
                    environment=service_env,
                    coverage=coverage,
                )
                if not full_ok:
                    return _fail_all(ac_ids, f"unit test suite failed: {full_detail}")

            if coverage:
                cov_ok, cov_detail = _coverage_ok(
                    tmp, state, settings.verify_min_coverage
                )
                if not cov_ok:
                    return _fail_all(ac_ids, cov_detail)

            if e2e_paths:
                if not (use_docker and settings.verify_services):
                    return _fail_all(
                        ac_ids,
                        "e2e tests require docker + verify_services",
                    )
                e2e_ok, e2e_detail, _ = _run_suite(
                    tmp,
                    e2e_paths,
                    settings,
                    docker_provider,
                    local_prepared,
                    network=network,
                    environment=service_env,
                    coverage=False,
                )
                if not e2e_ok:
                    return _fail_all(
                        ac_ids, f"e2e test suite failed: {e2e_detail}"
                    )
                full_detail = f"{full_detail}\n{e2e_detail}".strip()

            results: list[dict] = []
            if (
                not red_only
                and use_docker
                and settings.verify_smoke
                and image
                and (Path(tmp) / "app/api/main.py").is_file()
            ):
                ok, error = smoke_target(client, image, network or "", service_env)
                if not ok:
                    return _fail_all(ac_ids, error)

            for ac_id in sorted(ac_ids):
                if ac_id not in by_ac:
                    results.append(
                        {"ac_id": ac_id, "status": "fail", "detail": "sem teste associado"}
                    )
                else:
                    results.append(
                        {
                            "ac_id": ac_id,
                            "status": "ok",
                            "detail": f"suíte completa ok: {full_detail}"[:1200],
                        }
                    )
            for ac_id in by_ac:
                if ac_id not in ac_ids:
                    results.append(
                        {
                            "ac_id": ac_id,
                            "status": "fail",
                            "detail": "ac_id não corresponde a nenhum AC",
                        }
                    )
            return results
        finally:
            if stack is not None:
                stack.stop()


def _assertion_summary(detail: str) -> str:
    """Destaca as asserções/FAILED exatas para orientar o reparo da implementação."""
    lines: list[str] = []
    for raw in detail.splitlines():
        line = raw.strip()
        if line.startswith("FAILED") or line.startswith("E ") or "AssertionError" in line:
            lines.append(line[:300])
    head = "\n".join(list(dict.fromkeys(lines))[:20])[:1500]
    if not head:
        return detail
    return f"<assercoes-falhas>\n{head}\n</assercoes-falhas>\n{detail[:4000]}"


def _classify_failure(detail: str) -> str:
    text = detail.lower()
    environment = (
        "docker indisponível",
        "serviços indisponíveis",
        "timeout ao executar pytest",
        "timeout ao clonar",
        "falha ao clonar",
        "connection refused",
        "connection reset",
        "name or service not known",
        "temporary failure in name resolution",
        "could not connect",
        "operationalerror",
        "no daemon",
    )
    tests = (
        "importerror",
        "modulenotfounderror",
        "collecting",
        "test module",
        "testes fallback",
        "sem teste associado",
        "ac_id não corresponde",
        "no tests ran",
    )
    if any(token in text for token in environment):
        return "environment"
    if any(token in text for token in tests):
        return "tests"
    return "implementation"


def _repair_tests(state: PipelineState, error: str) -> PipelineState:
    from app.pipeline.nodes.test_author import test_author

    try:
        return test_author(state, repair_error=error)
    except Exception:  # noqa: BLE001
        return state


def _repair_impl(state: PipelineState, error: str) -> PipelineState:
    from app.pipeline.nodes.implement import implement

    try:
        return implement(state, repair_error=error)
    except Exception:  # noqa: BLE001
        return state


def verify(state: PipelineState) -> PipelineState:
    with get_tracer().start_as_current_span("verify"):
        attempts = 0
        environment_attempts = 0
        last_detail = ""
        results: list[dict] = []
        while attempts < MAX_REPAIR_ATTEMPTS:
            results = _build_results(state)
            all_ok = all(r["status"] == "ok" for r in results) and len(results) >= 1
            if all_ok:
                persist_status(
                    state.demand_id,
                    DemandStatus.verified.value,
                    test_results=results,
                    blocked_reason="",
                )
                return state.model_copy(
                    update={
                        "test_results": results,
                        "status": DemandStatus.verified.value,
                        "blocked_reason": "",
                    }
                )

            last_detail = next(
                (str(r.get("detail", "")) for r in results if r.get("status") != "ok"),
                "falha na verificação",
            )
            category = _classify_failure(last_detail)
            if category == "environment":
                environment_attempts += 1
                if environment_attempts > 1:
                    break
                attempts += 1
                continue

            guidance = _assertion_summary(last_detail)
            if category == "tests" and not state.test_seal:
                state = _repair_tests(state, guidance)
            else:
                state = _repair_impl(state, guidance)
            attempts += 1

        reason = f"bloqueada após {attempts} tentativas: {last_detail[:600]}"
        persist_status(
            state.demand_id,
            DemandStatus.blocked.value,
            test_results=results,
            blocked_reason=reason,
        )
        return state.model_copy(
            update={
                "test_results": results,
                "status": DemandStatus.blocked.value,
                "blocked_reason": reason,
            }
        )
