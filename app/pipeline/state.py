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


class FileChange(BaseModel):
    path: str = Field(min_length=1, max_length=500, description="caminho do arquivo relativo ao repo")
    content: str = Field(description="conteúdo do arquivo")


class Implementation(BaseModel):
    files: list[FileChange] = Field(min_length=1, description="arquivos criados/alterados")


class TestFile(BaseModel):
    path: str = Field(min_length=1, max_length=500, description="caminho do arquivo de teste")
    content: str = Field(description="conteúdo do teste")
    ac_id: str = Field(min_length=1, max_length=64, description="critério de aceite coberto")


class Tests(BaseModel):
    files: list[TestFile] = Field(min_length=1, description="arquivos de teste por AC")


class TestResult(BaseModel):
    ac_id: str = Field(description="critério de aceite")
    status: Literal["ok", "fail"] = Field(description="resultado da verificação")
    detail: str = Field(default="", description="motivo do fail/ok")


class ReviewFinding(BaseModel):
    severity: Literal["critical", "high", "medium", "low"] = Field(description="severidade")
    file: str = Field(default="", description="arquivo")
    issue: str = Field(description="problema")
    suggestion: str = Field(default="", description="sugestão")


class ReviewResult(BaseModel):
    slug: str = Field(description="slug do ReviewType")
    verdict: Literal["approved", "changes_required"] = Field(description="veredito da revisão")
    findings: list[ReviewFinding] = Field(default_factory=list, description="achados")


class PipelineState(BaseModel):
    demand_id: str
    project_id: str
    company_id: str
    title: str
    description: str
    target_files: list[str] = Field(default_factory=list)
    kind: str = "code"
    depends_on: list[str] = Field(default_factory=list)
    blocked_reason: str = ""
    status: str = "queued"
    classification: dict[str, Any] = Field(default_factory=dict)
    knowledge: dict[str, Any] = Field(default_factory=dict)
    plan: str = ""
    acceptance_criteria: list[dict[str, Any]] = Field(default_factory=list)
    implementation: dict[str, Any] = Field(default_factory=dict)
    tests: dict[str, Any] = Field(default_factory=dict)
    test_results: list[dict[str, Any]] = Field(default_factory=list)
    pr: dict[str, Any] = Field(default_factory=dict)
    review_results: list[dict[str, Any]] = Field(default_factory=list)
    review_verdict: str = ""
    messages: Annotated[list, add_messages] = Field(default_factory=list)