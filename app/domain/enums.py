"""Enums de domínio."""

import enum


class CompanyRole(enum.StrEnum):
    owner = "owner"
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