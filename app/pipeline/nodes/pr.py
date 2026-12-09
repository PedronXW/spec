"""Nó pr — abre PR no GitHub com a mudança (implementação + testes)."""

from app.config.settings import get_settings
from app.db.session import SessionLocal
from app.domain.enums import DemandStatus
from app.integrations.telemetry import get_tracer
from app.pipeline.persistence import persist_status
from app.pipeline.state import PipelineState
from app.repositories.project import ProjectRepository
from app.runner.git_ops import get_git_provider


def _repo_url(state: PipelineState) -> str | None:
    with SessionLocal() as db:
        project = ProjectRepository(db).get_by_id(state.project_id)
        return project.repo_url if project else None


def _files(state: PipelineState) -> list[dict]:
    impl = (state.implementation or {}).get("files", [])
    tests = (state.tests or {}).get("files", [])
    return [*impl, *tests]


def _pr_body(state: PipelineState) -> str:
    lines = [
        f"# {state.title}",
        "",
        f"**Descrição:** {state.description}",
        "",
        "## Plano",
        state.plan or "-",
        "",
        "## Critérios de aceite",
    ]
    for ac in state.acceptance_criteria:
        lines.append(f"- {ac.get('id')}: {ac.get('description')}")
    return "\n".join(lines)


def pr(state: PipelineState) -> PipelineState:
    with get_tracer().start_as_current_span("pr"):
        if state.status != DemandStatus.verified.value:
            return state

        repo_url = _repo_url(state)
        if not repo_url:
            return state

        branch = f"demand/{state.demand_id}"
        files = _files(state)
        body = _pr_body(state)

        settings = get_settings()
        provider = get_git_provider(settings)
        try:
            result = provider.commit_and_open_pr(
                repo_url=repo_url,
                branch=branch,
                files=files,
                title=state.title,
                body=body,
            )
        except Exception as e:  # noqa: BLE001
            pr_info = {"branch": branch, "error": str(e)}
            persist_status(state.demand_id, DemandStatus.pr_failed.value, pr=pr_info)
            return state.model_copy(update={"pr": pr_info, "status": DemandStatus.pr_failed.value})

        pr_info = {"branch": result["branch"], "url": result["url"]}
        persist_status(state.demand_id, DemandStatus.pr_ready.value, pr=pr_info)
        return state.model_copy(update={"pr": pr_info, "status": DemandStatus.pr_ready.value})