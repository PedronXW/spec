"""SCIM Users: provisionamento e desativação por organização."""

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    Organization,
    OrganizationMembership,
    User,
    Workspace,
    WorkspaceMembership,
)
from app.services.security import hash_password


class ScimError(Exception):
    pass


def _email(payload: dict) -> str:
    email = str(payload.get("userName") or "").strip()
    if not email:
        for item in payload.get("emails") or []:
            if item.get("primary"):
                email = str(item.get("value") or "").strip()
                break
    if not email or "@" not in email:
        raise ScimError("userName/email inválido")
    return email


def _workspace(db: Session, organization_id: str) -> Workspace:
    workspace = db.scalar(
        select(Workspace)
        .where(Workspace.organization_id == organization_id)
        .order_by(Workspace.created_at)
    )
    if workspace is None:
        workspace = Workspace(
            organization_id=organization_id, name="Default", slug="default"
        )
        db.add(workspace)
        db.flush()
    return workspace


def create_user(db: Session, company_id: str, payload: dict) -> User:
    organization = db.get(Organization, company_id)
    if organization is None:
        raise ScimError("organização inexistente")
    email = _email(payload)
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            company_id=company_id,
        )
        db.add(user)
        db.flush()
    else:
        user.company_id = company_id

    membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == company_id,
            OrganizationMembership.user_id == user.id,
        )
    )
    if membership is None:
        db.add(
            OrganizationMembership(
                organization_id=company_id, user_id=user.id, role="member"
            )
        )
    workspace = _workspace(db, company_id)
    ws_membership = db.scalar(
        select(WorkspaceMembership).where(
            WorkspaceMembership.workspace_id == workspace.id,
            WorkspaceMembership.user_id == user.id,
        )
    )
    if ws_membership is None:
        db.add(
            WorkspaceMembership(
                workspace_id=workspace.id, user_id=user.id, role="member"
            )
        )
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session, company_id: str) -> list[User]:
    return list(
        db.execute(
            select(User)
            .join(
                OrganizationMembership,
                OrganizationMembership.user_id == User.id,
            )
            .where(OrganizationMembership.organization_id == company_id)
            .order_by(User.email)
        ).scalars()
    )


def deactivate_user(db: Session, company_id: str, user_id: str) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise ScimError("usuário não encontrado")
    db.query(OrganizationMembership).filter_by(
        organization_id=company_id, user_id=user_id
    ).delete()
    workspace_ids = [
        row.id
        for row in db.scalars(
            select(Workspace).where(Workspace.organization_id == company_id)
        )
    ]
    if workspace_ids:
        db.query(WorkspaceMembership).filter(
            WorkspaceMembership.user_id == user_id,
            WorkspaceMembership.workspace_id.in_(workspace_ids),
        ).delete(synchronize_session=False)
    if user.company_id == company_id:
        user.company_id = None
    db.commit()
    db.refresh(user)
    return user


def to_scim(user: User, active: bool = True) -> dict:
    return {
        "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
        "id": user.id,
        "userName": user.email,
        "emails": [{"value": user.email, "primary": True}],
        "active": active,
    }
