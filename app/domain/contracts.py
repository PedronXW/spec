"""Shared, strict, versioned contracts exchanged by platform modules."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CONTRACT_VERSION = "1.0.0"

Severity = Literal["critical", "high", "medium", "low"]


class Contract(BaseModel):
    """Base for every v1 contract: strict fields, no unknown attributes."""

    model_config = ConfigDict(extra="forbid")


class Event(Contract):
    type: str = Field(min_length=1, max_length=100)
    actor: str = Field(min_length=1, max_length=50)
    tenant_id: str = Field(min_length=1, max_length=64)
    project_id: str = Field(min_length=1, max_length=64)
    run_id: str = Field(default="", max_length=64)
    correlation_id: str = Field(default="", max_length=64)
    payload: dict = Field(default_factory=dict)
    artifact_hash: str = Field(default="", max_length=128)
    created_at: str = Field(default="", max_length=64)


class Finding(Contract):
    severity: Severity
    file: str = Field(min_length=1, max_length=500)
    issue: str = Field(min_length=1, max_length=1000)
    line: int | None = Field(default=None, ge=1)
    suggestion: str = Field(default="", max_length=1000)
    evidence_ref: str = Field(default="", max_length=500)


class ReviewVerdict(Contract):
    status: Literal["approved", "changes_required"]
    findings: list[Finding] = Field(default_factory=list)
    blocking_severities: list[Severity] = Field(default_factory=list)


class EvidencePack(Contract):
    run_id: str = Field(min_length=1, max_length=64)
    project_id: str = Field(min_length=1, max_length=64)
    events: list[Event] = Field(default_factory=list)
    artifacts: list[dict] = Field(default_factory=list)
    verdict: ReviewVerdict | None = None
    cost: dict = Field(default_factory=dict)
    latency_ms: int = Field(default=0, ge=0)
    hashes: dict = Field(default_factory=dict)


class ExpectationPack(Contract):
    demand_id: str = Field(min_length=1, max_length=64)
    summary: str = Field(min_length=1, max_length=4000)
    acceptance_criteria: list[dict] = Field(default_factory=list)
    definition_of_done: list[str] = Field(default_factory=list)
    policies: dict = Field(default_factory=dict)
    contracts: dict = Field(default_factory=dict)
    risks: list[str] = Field(default_factory=list)


class PlanNode(Contract):
    id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    tool: str = Field(min_length=1, max_length=100)
    depends_on: list[str] = Field(default_factory=list)
    acceptance_checks: list[str] = Field(default_factory=list)
    params: dict = Field(default_factory=dict)


class PlanDAG(Contract):
    nodes: list[PlanNode] = Field(default_factory=list)


class ToolManifest(Contract):
    name: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=32)
    entrypoint: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=1000)
    inputs: dict = Field(default_factory=dict)
    outputs: dict = Field(default_factory=dict)
    policy: dict = Field(default_factory=dict)
    sandbox: dict = Field(default_factory=dict)


class CorrectionItem(Contract):
    id: str = Field(min_length=1, max_length=64)
    owner_role: str = Field(min_length=1, max_length=50)
    target: str = Field(min_length=1, max_length=500)
    change: str = Field(min_length=1, max_length=2000)
    severity: Severity
    acceptance_check: str = Field(min_length=1, max_length=500)
    ac_id: str = Field(default="", max_length=64)


class CorrectionList(Contract):
    cycle: int = Field(ge=0)
    items: list[CorrectionItem] = Field(default_factory=list)


class RoleVerdict(Contract):
    role: str = Field(min_length=1, max_length=50)
    verdict: Literal["approved", "changes_required"]
    findings: list[Finding] = Field(default_factory=list)


class AssemblyVerdict(Contract):
    status: Literal[
        "approved_for_dev_review", "needs_human_decision", "changes_required"
    ]
    votes: list[RoleVerdict] = Field(default_factory=list)
    correction_list: CorrectionList | None = None
    unresolved: list[Finding] = Field(default_factory=list)
    quorum_met: bool
    majority: bool


__all__ = [
    "CONTRACT_VERSION",
    "Severity",
    "Contract",
    "Event",
    "Finding",
    "ReviewVerdict",
    "EvidencePack",
    "ExpectationPack",
    "PlanNode",
    "PlanDAG",
    "ToolManifest",
    "CorrectionItem",
    "CorrectionList",
    "RoleVerdict",
    "AssemblyVerdict",
]
