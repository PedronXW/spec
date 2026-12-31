"""Nó knowledge — injeta índice do scan + review_slugs + regras do tipo."""

from app.domain.enums import DemandStatus, DemandType
from app.pipeline.state import PipelineState
from app.services.observability import get_tracer
from app.services.pipeline_data import load_knowledge
from app.services.pipeline_data import update_status as persist_status


def _load_knowledge(state: PipelineState) -> dict:
    classification = state.classification
    demand_type = classification.get("type", DemandType.dev.value)
    return load_knowledge(state.project_id, state.company_id, demand_type)


def knowledge_node(state: PipelineState) -> PipelineState:
    with get_tracer().start_as_current_span("knowledge"):
        knowledge_data = _load_knowledge(state)
        persist_status(state.demand_id, DemandStatus.knowledge_ready.value, knowledge=knowledge_data)
        return state.model_copy(update={"knowledge": knowledge_data, "status": DemandStatus.knowledge_ready.value})