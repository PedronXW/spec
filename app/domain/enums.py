"""Enums de domínio."""

import enum


class CompanyRole(enum.StrEnum):
    owner = "owner"
    admin = "admin"
    member = "member"


class OrganizationRole(enum.StrEnum):
    owner = "owner"
    admin = "admin"
    member = "member"


class WorkspaceRole(enum.StrEnum):
    admin = "admin"
    member = "member"


class ProjectRole(enum.StrEnum):
    owner = "owner"
    admin = "admin"
    member = "member"


class DemandType(enum.StrEnum):
    dev = "dev"
    ml = "ml"
    data_engineering = "data_engineering"


class DemandStatus(enum.StrEnum):
    created = "created"
    queued = "queued"
    classified = "classified"
    knowledge_ready = "knowledge_ready"
    analyzed = "analyzed"
    spec_ready = "spec_ready"
    spec_reviewed = "spec_reviewed"
    tests_authored = "tests_authored"
    tests_reviewed = "tests_reviewed"
    tests_red = "tests_red"
    implemented = "implemented"
    reviewed = "reviewed"
    blocked = "blocked"
    review_failed = "review_failed"
    verified = "verified"
    verified_failed = "verified_failed"
    pr_ready = "pr_ready"
    pr_failed = "pr_failed"
    in_review = "in_review"
    approved = "approved"
    rejected = "rejected"


class JobStatus(enum.StrEnum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"