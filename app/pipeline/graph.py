"""Grafo LangGraph da esteira (classify → ... → verify → pr → review_battery)."""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.pipeline.checkpointer import SqlAlchemyCheckpointSaver
from app.pipeline.nodes.analyze import analyze
from app.pipeline.nodes.classify import classify
from app.pipeline.nodes.implement import implement
from app.pipeline.nodes.knowledge import knowledge_node
from app.pipeline.nodes.pr import pr
from app.pipeline.nodes.review_battery import review_battery
from app.pipeline.nodes.test_author import test_author
from app.pipeline.nodes.test_red import test_red
from app.pipeline.nodes.verify import verify
from app.pipeline.state import PipelineState


def _route_after_verify(state: PipelineState) -> str:
    if state.status == "verified":
        return "pr"
    return END


@lru_cache
def build_graph():
    graph = StateGraph(PipelineState)
    graph.add_node("classify", classify)
    graph.add_node("knowledge", knowledge_node)
    graph.add_node("analyze", analyze)
    graph.add_node("implement", implement)
    graph.add_node("test_author", test_author)
    graph.add_node("test_red", test_red)
    graph.add_node("verify", verify)
    graph.add_node("pr", pr)
    graph.add_node("review_battery", review_battery)

    graph.add_edge(START, "classify")
    graph.add_edge("classify", "knowledge")
    graph.add_edge("knowledge", "analyze")
    graph.add_edge("analyze", "test_author")
    graph.add_edge("test_author", "test_red")
    graph.add_edge("test_red", "implement")
    graph.add_edge("implement", "verify")
    graph.add_conditional_edges("verify", _route_after_verify, {"pr": "pr", END: END})
    graph.add_edge("pr", "review_battery")
    graph.add_edge("review_battery", END)

    return graph.compile(checkpointer=SqlAlchemyCheckpointSaver())