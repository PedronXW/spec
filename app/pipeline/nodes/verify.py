"""Nó verify — valida cobertura por AC e sanidade (compile) dos testes."""

from app.domain.enums import DemandStatus
from app.integrations.telemetry import get_tracer
from app.pipeline.persistence import persist_status
from app.pipeline.state import PipelineState


def _check_compile(content: str) -> str | None:
    """Retorna erro se o conteúdo não compilar; None se ok."""
    if not isinstance(content, str) or not content.strip():
        return "teste vazio"
    try:
        compile(content, "<test>", "exec")
        return None
    except (SyntaxError, ValueError, TypeError) as e:
        return str(e)


def _build_results(state: PipelineState) -> list[dict]:
    ac_ids = {ac["id"] for ac in state.acceptance_criteria}
    files = (state.tests or {}).get("files", [])

    by_ac: dict[str, list[dict]] = {}
    for f in files:
        ac_id = f.get("ac_id", "")
        by_ac.setdefault(ac_id, []).append(f)

    results: list[dict] = []

    for ac_id, test_files in by_ac.items():
        if ac_id not in ac_ids:
            results.append(
                {"ac_id": ac_id, "status": "fail", "detail": "ac_id não corresponde a nenhum AC"}
            )
            continue
        errors = [e for e in (_check_compile(f.get("content", "")) for f in test_files) if e]
        if errors:
            results.append({"ac_id": ac_id, "status": "fail", "detail": "; ".join(errors)})
        else:
            results.append({"ac_id": ac_id, "status": "ok", "detail": "compila"})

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