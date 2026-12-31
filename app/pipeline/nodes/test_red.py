"""Nó test_red — prova que os testes falham sem a implementação e sela o hash."""

from pydantic import ValidationError

from app.domain.enums import DemandStatus
from app.pipeline.nodes.test_author import test_author
from app.pipeline.seal import tests_hash
from app.pipeline.state import PipelineState
from app.services.observability import get_tracer
from app.services.pipeline_data import update_status as persist_status


def test_red(state: PipelineState) -> PipelineState:
    with get_tracer().start_as_current_span("test_red"):
        seal = tests_hash(state.tests)
        test_plan = (state.spec or {}).get("test_plan") or []
        if not test_plan:
            # fluxo legado/sem plano: apenas registra o selo no estado
            return state.model_copy(update={"test_seal": seal})

        from app.pipeline.nodes import verify as verify_module

        attempts = 0
        evidence: dict = {}
        while attempts < 5:
            red_state = state.model_copy(
                update={
                    "implementation": {"files": []},
                    "test_seal": seal,
                }
            )
            results = verify_module._build_results(red_state, red_only=True)
            evidence = {"attempt": attempts + 1, "bruto_results": results}
            if results and all(r.get("status") == "fail" for r in results):
                persist_status(
                    state.demand_id,
                    DemandStatus.tests_red.value,
                    test_seal=seal,
                    red_evidence=evidence,
                )
                return state.model_copy(
                    update={
                        "test_seal": seal,
                        "red_evidence": evidence,
                        "status": DemandStatus.tests_red.value,
                    }
                )

            try:
                state = test_author(
                    state,
                    repair_error=(
                        "os testes passaram sem a implementação (vacuosos) ou "
                        "falharam por erro do próprio teste; gere testes que "
                        "realmente exercitem o AC e falhem sem o código"
                    ),
                )
                seal = tests_hash(state.tests)
            except (ValidationError, Exception):  # noqa: BLE001
                pass
            attempts += 1

        reason = f"red phase falhou após {attempts} tentativas"
        persist_status(
            state.demand_id,
            DemandStatus.blocked.value,
            blocked_reason=reason,
            test_seal=seal,
            red_evidence=evidence,
        )
        return state.model_copy(
            update={
                "test_seal": seal,
                "red_evidence": evidence,
                "status": DemandStatus.blocked.value,
                "blocked_reason": reason,
            }
        )
