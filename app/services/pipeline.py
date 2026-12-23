"""PipelineService — orquestra a esteira LangGraph."""

from app.db.session import SessionLocal
from app.domain.enums import DemandStatus
from app.pipeline.graph import build_graph
from app.pipeline.state import PipelineState
from app.repositories.demand import DemandRepository


class PipelineService:
    def run(self, demand_id: str) -> dict:
        """Executa a esteira (classify → knowledge → analyze → implement) para a demanda."""
        with SessionLocal() as db:
            demand = DemandRepository(db).get_by_id(demand_id)
            if demand is None:
                raise ValueError(f"demanda {demand_id} não encontrada")

            initial = PipelineState(
                demand_id=demand.id,
                project_id=demand.project_id,
                company_id=demand.company_id,
                title=demand.title,
                description=demand.description,
                target_files=list(demand.target_files or []),
                kind=demand.kind or "code",
                depends_on=list(demand.depends_on or []),
                blocked_reason=demand.blocked_reason or "",
                spec=demand.spec or {},
                spec_approved=bool(demand.spec_approved),
                test_seal=demand.test_seal or "",
                status=DemandStatus.queued.value,
                classification=dict(demand.classification or {}),
                knowledge=dict(demand.knowledge or {}),
                plan=demand.plan or "",
                acceptance_criteria=list(demand.acceptance_criteria or []),
                implementation=dict(demand.implementation or {}),
                tests=dict(demand.tests or {}),
                test_results=list(demand.test_results or []),
                pr=dict(demand.pr or {}),
                review_results=list(demand.review_results or []),
                review_verdict=demand.review_verdict or "",
            )

        graph = build_graph()
        config = {"configurable": {"thread_id": f"demand:{demand_id}"}}
        result = graph.invoke(initial, config=config)

        return {
            "demand_id": demand_id,
            "status": result.get("status", DemandStatus.queued.value),
            "classification": result.get("classification", {}),
            "knowledge": result.get("knowledge", {}),
            "plan": result.get("plan", ""),
            "acceptance_criteria": result.get("acceptance_criteria", []),
            "implementation": result.get("implementation", {}),
            "tests": result.get("tests", {}),
            "test_results": result.get("test_results", []),
            "pr": result.get("pr", {}),
            "review_results": result.get("review_results", []),
            "review_verdict": result.get("review_verdict", ""),
        }