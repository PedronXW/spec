"""Repositório de provisionamento SCIM."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    Organization,
    OrganizationMembership,
    User,
    Workspace,
    WorkspaceMembership,
)


class ScimRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_organization(self, organization_id: str) -> Organization | None:
        return self.db.get(Organization, organization_id)

    def get_user(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def get_user_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def add_user(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user

    def get_org_membership(
        self, organization_id: str, user_id: str
    ) -> OrganizationMembership | None:
        return self.db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.user_id == user_id,
            )
        )

    def add_org_membership(
        self, organization_id: str, user_id: str, role: str
    ) -> None:
        self.db.add(
            OrganizationMembership(
                organization_id=organization_id, user_id=user_id, role=role
            )
        )

    def get_workspace_membership(
        self, workspace_id: str, user_id: str
    ) -> WorkspaceMembership | None:
        return self.db.scalar(
            select(WorkspaceMembership).where(
                WorkspaceMembership.workspace_id == workspace_id,
                WorkspaceMembership.user_id == user_id,
            )
        )

    def add_workspace_membership(
        self, workspace_id: str, user_id: str, role: str
    ) -> None:
        self.db.add(
            WorkspaceMembership(
                workspace_id=workspace_id, user_id=user_id, role=role
            )
        )

    def first_workspace(self, organization_id: str) -> Workspace | None:
        return self.db.scalar(
            select(Workspace)
            .where(Workspace.organization_id == organization_id)
            .order_by(Workspace.created_at)
        )

    def add_workspace(self, workspace: Workspace) -> Workspace:
        self.db.add(workspace)
        self.db.flush()
        return workspace

    def list_users(self, organization_id: str) -> list[User]:
        return list(
            self.db.execute(
                select(User)
                .join(
                    OrganizationMembership,
                    OrganizationMembership.user_id == User.id,
                )
                .where(OrganizationMembership.organization_id == organization_id)
                .order_by(User.email)
            ).scalars()
        )

    def delete_org_membership(self, organization_id: str, user_id: str) -> None:
        self.db.query(OrganizationMembership).filter_by(
            organization_id=organization_id, user_id=user_id
        ).delete()

    def workspace_ids(self, organization_id: str) -> list[str]:
        return [
            row.id
            for row in self.db.scalars(
                select(Workspace).where(Workspace.organization_id == organization_id)
            )
        ]

    def delete_workspace_memberships(
        self, user_id: str, workspace_ids: list[str]
    ) -> None:
        if not workspace_ids:
            return
        self.db.query(WorkspaceMembership).filter(
            WorkspaceMembership.user_id == user_id,
            WorkspaceMembership.workspace_id.in_(workspace_ids),
        ).delete(synchronize_session=False)

    def refresh(self, user: User) -> None:
        self.db.refresh(user)
