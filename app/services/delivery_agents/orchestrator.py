"""Orquestrador v1: Oracle -> Morpheus -> Smith -> Neo."""

from dataclasses import dataclass, field
from pathlib import Path

from app.domain.contracts import ExpectationPack, PlanDAG, ReviewVerdict
from app.pipeline.state import PipelineState
from app.services.delivery_agents.morpheus import plan_from_expectation
from app.services.delivery_agents.neo import apply_artifacts
from app.services.delivery_agents.oracle import expectation_from_state
from app.services.delivery_agents.smith import smith_review


class OrchestratorError(Exception):
    pass


@dataclass
class DeliveryResult:
    expectation: ExpectationPack
    plan: PlanDAG
    verdict: ReviewVerdict
    applied: list[str] = field(default_factory=list)


def run_delivery(
    state: PipelineState,
    root: Path,
) -> DeliveryResult:
    expectation = expectation_from_state(state)
    test_plan = (state.spec or {}).get("test_plan") or []
    plan = plan_from_expectation(expectation, test_plan)

    artifacts = (state.implementation or {}).get("files") or []
    if not artifacts:
        raise OrchestratorError("implementação ausente")

    verdict = smith_review(artifacts, allowed_paths=state.target_files or None)
    if verdict.status != "approved":
        return DeliveryResult(
            expectation=expectation, plan=plan, verdict=verdict, applied=[]
        )

    applied = apply_artifacts(root, artifacts)
    return DeliveryResult(
        expectation=expectation, plan=plan, verdict=verdict, applied=applied
    )
