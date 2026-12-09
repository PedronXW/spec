"""Estado tipado da esteira LangGraph."""

from typing import Annotated, Any, Literal

from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class Classification(BaseModel):
    sector: str = Field(min_length=1, max_length=100, description="setor da demanda")
    project: str = Field(min_length=1, max_length=255, description="nome do projeto envolvido")
    type: Literal["dev", "ml", "data_engineering"] = Field(description="tipo da demanda")


class AcceptanceCriterion(BaseModel):
    id: str = Field(min_length=1, max_length=64, description="id único do critério")
    description: str = Field(min_length=1, max_length=500, description="descrição do critério")


class Analysis(BaseModel):
    plan: str = Field(min_length=1, max_length=2000, description="o que precisa ser feito")
    acceptance_criteria: list[AcceptanceCriterion] = Field(
        min_length=1, description="critérios de aceite"
    )


class PipelineState(BaseModel):
    demand_id: str
    project_id: str
    company_id: str
    title: str
    description: str
    status: str = "queued"
    classification: dict[str, Any] = Field(default_factory=dict)
    knowledge: dict[str, Any] = Field(default_factory=dict)
    plan: str = ""
    acceptance_criteria: list[dict[str, Any]] = Field(default_factory=list)
    messages: Annotated[list, add_messages] = Field(default_factory=list)