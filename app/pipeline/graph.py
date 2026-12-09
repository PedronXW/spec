"""Grafo LangGraph da esteira (classify → knowledge)."""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.pipeline.checkpointer import SqlAlchemyCheckpointSaver
from app.pipeline.nodes.classify import classify
from app.pipeline.nodes.knowledge import knowledge_node
from app.pipeline.state import PipelineState


@lru_cache
def build_graph():
    graph = StateGraph(PipelineState)
    graph.add_node("classify", classify)
    graph.add_node("knowledge", knowledge_node)

    graph.add_edge(START, "classify")
    graph.add_edge("classify", "knowledge")
    graph.add_edge("knowledge", END)

    return graph.compile(checkpointer=SqlAlchemyCheckpointSaver())