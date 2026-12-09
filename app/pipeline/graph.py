"""Grafo LangGraph da esteira (classify → knowledge → analyze → implement)."""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.pipeline.checkpointer import SqlAlchemyCheckpointSaver
from app.pipeline.nodes.analyze import analyze
from app.pipeline.nodes.classify import classify
from app.pipeline.nodes.implement import implement
from app.pipeline.nodes.knowledge import knowledge_node
from app.pipeline.state import PipelineState


@lru_cache
def build_graph():
    graph = StateGraph(PipelineState)
    graph.add_node("classify", classify)
    graph.add_node("knowledge", knowledge_node)
    graph.add_node("analyze", analyze)
    graph.add_node("implement", implement)

    graph.add_edge(START, "classify")
    graph.add_edge("classify", "knowledge")
    graph.add_edge("knowledge", "analyze")
    graph.add_edge("analyze", "implement")
    graph.add_edge("implement", END)

    return graph.compile(checkpointer=SqlAlchemyCheckpointSaver())