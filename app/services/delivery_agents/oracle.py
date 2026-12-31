"""Oráculo: traduz demanda/spec em ExpectationPack."""

from app.domain.capabilities import merged_capabilities
from app.domain.contracts import ExpectationPack
from app.pipeline.state import PipelineState


class OracleError(Exception):
    pass


def expectation_from_state(state: PipelineState) -> ExpectationPack:
    spec = state.spec or {}
    criteria = state.acceptance_criteria or spec.get("acceptance_criteria") or []
    if not criteria:
        raise OracleError("demanda sem critérios de aceite")

    knowledge = state.knowledge or {}
    capabilities = merged_capabilities(
        knowledge.get("capabilities") or spec.get("capabilities")
    )
    policies = {
        "capabilities": capabilities,
        "artifact_language": knowledge.get("artifact_language", "en"),
        "require_spec_approval": bool(
            knowledge.get("require_spec_approval", False)
        ),
        "merge_policy": "manual",
    }
    definition_of_done = [
        f"{ac.get('id')}: {ac.get('title') or ac.get('description', '')}".strip()
        for ac in criteria
    ]
    return ExpectationPack(
        demand_id=state.demand_id,
        summary=state.plan or state.title,
        acceptance_criteria=criteria,
        definition_of_done=definition_of_done,
        policies=policies,
        contracts=spec.get("contract") or spec.get("contracts") or {},
        risks=spec.get("risks") or [],
    )
