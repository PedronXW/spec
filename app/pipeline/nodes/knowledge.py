"""Nó knowledge — injeta índice do scan + review_slugs + regras do tipo."""

from app.db.session import SessionLocal
from app.domain.enums import DemandStatus, DemandType
from app.integrations.telemetry import get_tracer
from app.pipeline.persistence import persist_status
from app.pipeline.state import PipelineState
from app.repositories.project import ProjectRepository
from app.repositories.review_type import ReviewTypeRepository


def _load_knowledge(state: PipelineState) -> dict:
    with SessionLocal() as db:
        repo = ProjectRepository(db)
        config = repo.get_config(state.project_id)
        index = repo.get_knowledge_index(state.project_id)

        classification = state.classification
        demand_type = classification.get("type", DemandType.dev.value)
        rules = {}
        if config is not None:
            rules = (config.types or {}).get(demand_type, {})

        index_data = None
        if index is not None:
            index_data = {
                "files": index.files if index else [],
                "metadata": index.meta if index else {},
            }

        # None = não configurado → revisões habilitadas da empresa; [] = nenhuma.
        if config is not None and config.review_slugs is not None:
            review_slugs = config.review_slugs
        else:
            review_slugs = ReviewTypeRepository(db).list_slugs(
                state.company_id, enabled_only=True
            )

        return {
            "index": index_data,
            "review_slugs": review_slugs,
            "rules": rules,
            "require_spec_approval": bool(config.require_spec_approval)
            if config is not None
            else False,
            "artifact_language": (config.artifact_language or "en")
            if config is not None
            else "en",
            "capabilities": (config.capabilities or {})
            if config is not None
            else {},
        }


def knowledge_node(state: PipelineState) -> PipelineState:
    with get_tracer().start_as_current_span("knowledge"):
        knowledge_data = _load_knowledge(state)
        persist_status(state.demand_id, DemandStatus.knowledge_ready.value, knowledge=knowledge_data)
        return state.model_copy(update={"knowledge": knowledge_data, "status": DemandStatus.knowledge_ready.value})