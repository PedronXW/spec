"""SCIM Users: provisionamento e desativação por organização."""

import secrets

from sqlalchemy.orm import Session

from app.db.models import User, Workspace
from app.repositories.scim import ScimRepository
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


def _workspace(repo: ScimRepository, organization_id: str) -> Workspace:
    workspace = repo.first_workspace(organization_id)
    if workspace is None:
        workspace = repo.add_workspace(
            Workspace(
                organization_id=organization_id, name="Default", slug="default"
            )
        )
    return workspace


def create_user(db: Session, company_id: str, payload: dict) -> User:
    repo = ScimRepository(db)
    if repo.get_organization(company_id) is None:
        raise ScimError("organização inexistente")
    email = _email(payload)
    user = repo.get_user_by_email(email)
    if user is None:
        user = repo.add_user(
            User(
                email=email,
                password_hash=hash_password(secrets.token_urlsafe(32)),
                company_id=company_id,
            )
        )
    else:
        user.company_id = company_id

    if repo.get_org_membership(company_id, user.id) is None:
        repo.add_org_membership(company_id, user.id, "member")
    workspace = _workspace(repo, company_id)
    if repo.get_workspace_membership(workspace.id, user.id) is None:
        repo.add_workspace_membership(workspace.id, user.id, "member")
    db.commit()
    repo.refresh(user)
    return user


def list_users(db: Session, company_id: str) -> list[User]:
    return ScimRepository(db).list_users(company_id)


def deactivate_user(db: Session, company_id: str, user_id: str) -> User:
    repo = ScimRepository(db)
    user = repo.get_user(user_id)
    if user is None:
        raise ScimError("usuário não encontrado")
    repo.delete_org_membership(company_id, user_id)
    repo.delete_workspace_memberships(user_id, repo.workspace_ids(company_id))
    if user.company_id == company_id:
        user.company_id = None
    db.commit()
    repo.refresh(user)
    return user


def to_scim(user: User, active: bool = True) -> dict:
    return {
        "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
        "id": user.id,
        "userName": user.email,
        "emails": [{"value": user.email, "primary": True}],
        "active": active,
    }
