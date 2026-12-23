"""Grafo LangGraph da esteira (classify → ... → verify → pr → review_battery)."""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.domain.enums import DemandStatus
from app.pipeline.checkpointer import SqlAlchemyCheckpointSaver
from app.pipeline.nodes.analyze import analyze
from app.pipeline.nodes.classify import classify
from app.pipeline.nodes.implement import implement
from app.pipeline.nodes.knowledge import knowledge_node
from app.pipeline.nodes.pr import pr
from app.pipeline.nodes.review_battery import review_battery
from app.pipeline.nodes.spec_review import spec_review
from app.pipeline.nodes.test_author import test_author
from app.pipeline.nodes.test_red import test_red
from app.pipeline.nodes.test_review import test_review
from app.pipeline.nodes.verify import verify
from app.pipeline.state import PipelineState


def _route_after_verify(state: PipelineState) -> str:
    if state.status == "verified":
        return "pr"
    return END


def _blocked(state: PipelineState) -> bool:
    return state.status == DemandStatus.blocked.value


def _route_after_analyze(state: PipelineState) -> str:
    if state.status == DemandStatus.spec_ready.value:
        return END
    return "spec_review"


def _route_after_spec_review(state: PipelineState) -> str:
    return END if _blocked(state) else "test_author"


def _route_after_test_review(state: PipelineState) -> str:
    return END if _blocked(state) else "test_red"


def _route_after_test_red(state: PipelineState) -> str:
    return END if _blocked(state) else "implement"


@lru_cache
def build_graph():
    graph = StateGraph(PipelineState)
    graph.add_node("classify", classify)
    graph.add_node("knowledge", knowledge_node)
    graph.add_node("analyze", analyze)
    graph.add_node("spec_review", spec_review)
    graph.add_node("test_author", test_author)
    graph.add_node("test_review", test_review)
    graph.add_node("test_red", test_red)
    graph.add_node("implement", implement)
    graph.add_node("verify", verify)
    graph.add_node("pr", pr)
    graph.add_node("review_battery", review_battery)

    graph.add_edge(START, "classify")
    graph.add_edge("classify", "knowledge")
    graph.add_edge("knowledge", "analyze")
    graph.add_conditional_edges(
        "analyze", _route_after_analyze, {"spec_review": "spec_review", END: END}
    )
    graph.add_conditional_edges(
        "spec_review", _route_after_spec_review, {"test_author": "test_author", END: END}
    )
    graph.add_edge("test_author", "test_review")
    graph.add_conditional_edges(
        "test_review", _route_after_test_review, {"test_red": "test_red", END: END}
    )
    graph.add_conditional_edges(
        "test_red", _route_after_test_red, {"implement": "implement", END: END}
    )
    graph.add_edge("implement", "verify")
    graph.add_conditional_edges("verify", _route_after_verify, {"pr": "pr", END: END})
    graph.add_edge("pr", "review_battery")
    graph.add_edge("review_battery", END)

    return graph.compile(checkpointer=SqlAlchemyCheckpointSaver())
