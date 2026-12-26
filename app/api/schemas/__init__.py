"""Schemas Pydantic da API."""

import json
import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.domain.enums import (
    CompanyRole,
    DemandStatus,
    DemandType,
    JobStatus,
    ProjectRole,
)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    company_name: str = Field(min_length=1)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class UserOut(BaseModel):
    id: str
    email: EmailStr
    company_id: str | None
    company_role: CompanyRole
    organization_id: str | None = None
    workspace_id: str | None = None
    organization_role: str | None = None
    workspace_role: str | None = None

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    user: UserOut


class AddCompanyMemberRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    company_role: CompanyRole


class CompanyOut(BaseModel):
    id: str
    name: str
    members_count: int


class CompanyUpdate(BaseModel):
    name: str = Field(min_length=1)

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("nome não pode ser vazio")
        return v


class MemberRoleUpdate(BaseModel):
    company_role: CompanyRole


class AddProjectMemberRequest(BaseModel):
    email: EmailStr
    role: ProjectRole


class CreateRepoRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9._-]+$")
    description: str = ""
    private: bool | None = None

    @field_validator("name")
    @classmethod
    def _name_valid(cls, v: str) -> str:
        if v in {".", ".."} or v.endswith(".git"):
            raise ValueError("nome de repositório inválido para o GitHub")
        return v


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1)
    repo_url: str | None = Field(default=None, min_length=1)
    type: DemandType = DemandType.dev
    create_repo: CreateRepoRequest | None = None


class ProjectOut(BaseModel):
    id: str
    company_id: str
    organization_id: str | None = None
    workspace_id: str | None = None
    name: str
    repo_url: str
    type: DemandType
    description: str = ""


class ProjectMemberOut(BaseModel):
    id: str
    project_id: str
    user_id: str
    role: ProjectRole


class ProjectMemberListOut(BaseModel):
    id: str
    email: EmailStr
    role: ProjectRole | None


class ProjectConfigOut(BaseModel):
    review_slugs: list[str]
    merge_policy: str
    require_spec_approval: bool = False
    artifact_language: str = "en"
    capabilities: dict = Field(default_factory=dict)
    types: dict
    repo_private: bool = True
    repo_name: str = ""
    repo_description: str = ""


class ProjectConfigUpdate(BaseModel):
    review_slugs: list[str] | None = None
    merge_policy: str | None = None
    require_spec_approval: bool | None = None
    artifact_language: str | None = None
    capabilities: dict | None = None
    repo_private: bool | None = None
    repo_name: str | None = None
    repo_description: str | None = None
    types: dict | None = None


class ScanResultOut(BaseModel):
    index: dict


class DemandCreate(BaseModel):
    title: str = Field(min_length=1)
    description: str = ""
    project_id: str
    target_files: list[str] = Field(default_factory=list)
    kind: str = "code"
    depends_on: list[str] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("título não pode ser vazio")
        return v.strip()

    @field_validator("kind")
    @classmethod
    def _kind_valid(cls, v: str) -> str:
        if v not in {"code", "docs", "infra"}:
            raise ValueError("kind deve ser code, docs ou infra")
        return v

    @field_validator("target_files")
    @classmethod
    def _target_files_safe(cls, v: list[str]) -> list[str]:
        if len(v) > 50:
            raise ValueError("target_files: no máximo 50 arquivos")
        pattern = re.compile(r"^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*$")
        for path in v:
            if len(path) > 200 or not pattern.match(path) or ".." in path.split("/"):
                raise ValueError(f"target_files inválido: {path}")
        return v


class DemandOut(BaseModel):
    id: str
    company_id: str
    project_id: str
    title: str
    description: str
    target_files: list[str] = Field(default_factory=list)
    kind: str = "code"
    depends_on: list[str] = Field(default_factory=list)
    blocked_reason: str = ""
    spec: dict = Field(default_factory=dict)
    spec_approved: bool = False
    test_seal: str = ""
    status: DemandStatus
    sector: str | None = None
    classification: dict = Field(default_factory=dict)
    knowledge: dict = Field(default_factory=dict)
    plan: str = ""
    acceptance_criteria: list = Field(default_factory=list)
    implementation: dict = Field(default_factory=dict)
    tests: dict = Field(default_factory=dict)
    test_results: list = Field(default_factory=list)
    pr: dict = Field(default_factory=dict)
    review_results: list = Field(default_factory=list)
    review_verdict: str = ""
    preview: dict = Field(default_factory=dict)
    review: dict = Field(default_factory=dict)
    status_history: list = Field(default_factory=list)
    created_at: str | None = None


class DemandDetailOut(DemandOut):
    latest_job: dict | None = None


class JobOut(BaseModel):
    id: str
    demand_id: str
    status: JobStatus


class ReviewTypeCreate(BaseModel):
    slug: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=100)
    description: str = ""
    prompt: str = Field(min_length=1)
    blocking_severities: list[str] = Field(default_factory=list)
    model: str | None = None
    temperature: float = 0.0


class ReviewTypeUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    prompt: str | None = None
    blocking_severities: list[str] | None = None
    model: str | None = None
    temperature: float | None = None
    enabled: bool | None = None


class RejectReviewRequest(BaseModel):
    feedback: str = Field(min_length=1, max_length=2000)

    @field_validator("feedback")
    @classmethod
    def _feedback_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("feedback não pode ser vazio")
        return v.strip()


class ReviewTypeOut(BaseModel):
    company_id: str
    slug: str
    name: str
    description: str
    prompt: str
    blocking_severities: list
    model: str | None
    temperature: float
    is_base: bool
    enabled: bool

class EventCreate(BaseModel):
    model_config = {"extra": "forbid"}

    project_id: str = Field(min_length=1, max_length=64)
    type: str = Field(min_length=1, max_length=100)
    actor: str = Field(min_length=1, max_length=50)
    run_id: str = Field(default="", max_length=64)
    correlation_id: str = Field(default="", max_length=64)
    payload: dict = Field(default_factory=dict)
    artifact_hash: str = Field(default="", max_length=128)
    idempotency_key: str | None = Field(default=None, max_length=128)

    @field_validator("payload")
    @classmethod
    def _payload_size(cls, value: dict) -> dict:
        if len(json.dumps(value, ensure_ascii=False)) > 65536:
            raise ValueError("payload excede 64KB")
        return value


class EventOut(BaseModel):
    model_config = {"extra": "forbid"}

    seq: int
    id: str
    project_id: str
    run_id: str
    correlation_id: str
    type: str
    actor: str
    payload: dict
    artifact_hash: str
    created_at: str = ""


class ApiTokenCreate(BaseModel):
    owner_type: str
    owner_id: str = Field(min_length=1)
    name: str = ""
    scopes: list[str] = Field(default_factory=list)
    expires_in_days: int | None = None


class ApiTokenOut(BaseModel):
    id: str
    owner_type: str
    owner_id: str
    name: str
    scopes: list[str]
    prefix: str
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ApiTokenCreated(ApiTokenOut):
    token: str


class ApiTokenWhoami(BaseModel):
    token_id: str
    owner_type: str
    owner_id: str
    organization_id: str
    workspace_id: str | None = None
    scopes: list[str]


class DeliveryRequest(BaseModel):
    summary: str = Field(min_length=1)
    acceptance_criteria: list[dict] = Field(min_length=1)
    contract: dict = Field(default_factory=dict)
    test_plan: list[dict] = Field(default_factory=list)
    implementation: list[dict] = Field(min_length=1)
    target_files: list[str] = Field(default_factory=list)


class DeliveryResponse(BaseModel):
    run_id: str
    status: str
    expectation: dict
    plan: dict
    verdict: dict
    applied: list[str]
