"""Estado tipado da esteira LangGraph."""

from typing import Annotated, Any, Literal

from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class Classification(BaseModel):
    sector: str = Field(min_length=1, max_length=100, description="setor da demanda")
    project: str = Field(min_length=1, max_length=255, description="nome do projeto envolvido")
    type: Literal["dev", "ml", "data_engineering"] = Field(description="tipo da demanda")


class PipelineState(BaseModel):
    demand_id: str
    project_id: str
    company_id: str
    title: str
    description: str
    status: str = "queued"
    classification: dict[str, Any] = Field(default_factory=dict)
    knowledge: dict[str, Any] = Field(default_factory=dict)
    messages: Annotated[list, add_messages] = Field(default_factory=list)