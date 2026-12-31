"""Repositórios de tenancy: organization, company, workspace e memberships."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Company,
    Organization,
    OrganizationMembership,
    User,
    Workspace,
    WorkspaceMembership,
)


class OrganizationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, organization_id: str) -> Organization | None:
        return self.db.get(Organization, organization_id)

    def create(self, name: str, slug: str) -> Organization:
        organization = Organization(name=name, slug=slug)
        self.db.add(organization)
        self.db.flush()
        return organization


class CompanyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, company_id: str) -> Company | None:
        return self.db.get(Company, company_id)

    def create(self, company_id: str, name: str) -> Company:
        company = Company(id=company_id, name=name)
        self.db.add(company)
        self.db.flush()
        return company

    def count_members(self, company_id: str) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(User)
                .where(User.company_id == company_id)
            )
            or 0
        )

    def count_owners(self, company_id: str) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(User)
                .where(
                    User.company_id == company_id,
                    User.company_role == "owner",
                )
            )
            or 0
        )

    def list_members(self, company_id: str) -> list[User]:
        return list(
            self.db.scalars(
                select(User)
                .where(User.company_id == company_id)
                .order_by(User.email)
            ).all()
        )


class WorkspaceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, workspace_id: str) -> Workspace | None:
        return self.db.get(Workspace, workspace_id)

    def first_for_org(self, organization_id: str) -> Workspace | None:
        return self.db.scalar(
            select(Workspace)
            .where(Workspace.organization_id == organization_id)
            .order_by(Workspace.created_at)
        )

    def first_or_create_default(self, organization_id: str) -> Workspace:
        workspace = self.first_for_org(organization_id)
        if workspace is None:
            workspace = Workspace(
                organization_id=organization_id, name="Default", slug="default"
            )
            self.db.add(workspace)
            self.db.flush()
        return workspace


class MembershipRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def org_for_user(self, user_id: str) -> OrganizationMembership | None:
        return self.db.scalar(
            select(OrganizationMembership)
            .where(OrganizationMembership.user_id == user_id)
            .order_by(OrganizationMembership.created_at)
        )

    def workspace_for_user(
        self, user_id: str, organization_id: str
    ) -> WorkspaceMembership | None:
        return self.db.scalar(
            select(WorkspaceMembership)
            .join(Workspace, Workspace.id == WorkspaceMembership.workspace_id)
            .where(
                WorkspaceMembership.user_id == user_id,
                Workspace.organization_id == organization_id,
            )
            .order_by(WorkspaceMembership.created_at)
        )

    def get_org(
        self, organization_id: str, user_id: str
    ) -> OrganizationMembership | None:
        return self.db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.user_id == user_id,
            )
        )

    def add_org(self, organization_id: str, user_id: str, role: str) -> None:
        self.db.add(
            OrganizationMembership(
                organization_id=organization_id, user_id=user_id, role=role
            )
        )

    def add_workspace(self, workspace_id: str, user_id: str, role: str) -> None:
        self.db.add(
            WorkspaceMembership(
                workspace_id=workspace_id, user_id=user_id, role=role
            )
        )

    def workspaces_for_user(
        self, user_id: str, organization_id: str
    ) -> list[WorkspaceMembership]:
        return list(
            self.db.scalars(
                select(WorkspaceMembership)
                .join(Workspace, Workspace.id == WorkspaceMembership.workspace_id)
                .where(
                    Workspace.organization_id == organization_id,
                    WorkspaceMembership.user_id == user_id,
                )
            ).all()
        )

    def delete_org(self, organization_id: str, user_id: str) -> None:
        self.db.query(OrganizationMembership).filter_by(
            organization_id=organization_id, user_id=user_id
        ).delete()

    def delete_workspaces_for_user(self, user_id: str) -> None:
        self.db.query(WorkspaceMembership).filter_by(user_id=user_id).delete()
