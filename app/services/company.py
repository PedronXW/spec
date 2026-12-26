"""Serviço de company (empresa e membros)."""

from sqlalchemy import func, select

from app.db.models import (
    Company,
    Organization,
    OrganizationMembership,
    User,
    Workspace,
    WorkspaceMembership,
)
from app.db.session import SessionLocal
from app.domain.enums import CompanyRole
from app.repositories.user import UserRepository
from app.services.auth import DuplicateEmailError
from app.services.rbac import NotFound, PermissionDenied, require_company_role
from app.services.security import hash_password


class CompanyRuleError(Exception):
    pass


def _create_member_in_company(
    db,
    company_id: str,
    email: str,
    password: str,
    company_role: str,
) -> User:
    users = UserRepository(db)
    if users.get_by_email(email):
        raise DuplicateEmailError("email já cadastrado")
    user = users.create(email, hash_password(password), company_id, company_role)
    organization = db.get(Organization, company_id)
    if organization is not None:
        workspace = (
            db.query(Workspace)
            .filter_by(organization_id=company_id)
            .order_by(Workspace.created_at)
            .first()
        )
        if workspace is None:
            workspace = Workspace(
                organization_id=company_id, name="Default", slug="default"
            )
            db.add(workspace)
            db.flush()
        db.add(
            OrganizationMembership(
                organization_id=company_id, user_id=user.id, role=company_role
            )
        )
        db.add(
            WorkspaceMembership(
                workspace_id=workspace.id,
                user_id=user.id,
                role="admin" if company_role in {"owner", "admin"} else "member",
            )
        )
    return user


def add_company_member(
    actor: User,
    email: str,
    password: str,
    company_role: str,
) -> dict:
    role = CompanyRole(company_role)

    with SessionLocal() as db:
        if actor.company_id is None:
            raise PermissionDenied()

        if actor.company_role not in {CompanyRole.owner.value, CompanyRole.admin.value}:
            raise PermissionDenied()

        if role is CompanyRole.owner:
            raise PermissionDenied("apenas o owner pode designar owners")

        if role is CompanyRole.admin and actor.company_role != CompanyRole.owner.value:
            raise PermissionDenied("apenas o owner pode criar admins")

        user = _create_member_in_company(
            db, actor.company_id, email, password, role.value
        )
        db.commit()
        return {
            "id": user.id,
            "email": user.email,
            "company_id": user.company_id,
            "company_role": user.company_role,
        }


def list_company_members(actor: User) -> list[dict]:
    """Lista os membros da company (owner/admin)."""
    if actor.company_id is None:
        raise PermissionDenied()
    if actor.company_role not in {CompanyRole.owner.value, CompanyRole.admin.value}:
        raise PermissionDenied()

    with SessionLocal() as db:
        users = db.scalars(
            select(User).where(User.company_id == actor.company_id).order_by(User.email)
        ).all()
        return [
            {
                "id": u.id,
                "email": u.email,
                "company_id": u.company_id,
                "company_role": u.company_role,
            }
            for u in users
        ]


def get_company(actor: User) -> dict:
    """Info da empresa do ator (qualquer membro autenticado)."""
    if actor.company_id is None:
        raise PermissionDenied()
    with SessionLocal() as db:
        company = db.get(Company, actor.company_id)
        if company is None:
            raise NotFound()
        count = db.scalar(
            select(func.count()).select_from(User).where(User.company_id == actor.company_id)
        )
        return {
            "id": company.id,
            "name": company.name,
            "members_count": count or 0,
        }


def update_company(actor: User, name: str) -> dict:
    """Atualiza o nome da empresa (owner/admin)."""
    require_company_role(actor, {CompanyRole.owner.value, CompanyRole.admin.value})
    with SessionLocal() as db:
        company = db.get(Company, actor.company_id)
        if company is None:
            raise NotFound()
        company.name = name
        count = db.scalar(
            select(func.count()).select_from(User).where(User.company_id == actor.company_id)
        )
        db.commit()
        return {
            "id": company.id,
            "name": company.name,
            "members_count": count or 0,
        }


def _count_owners(db, company_id: str) -> int:
    return db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.company_id == company_id, User.company_role == CompanyRole.owner.value)
    ) or 0


def update_member_role(actor: User, target_user_id: str, new_role: str) -> dict:
    """Muda o cargo de um membro da company (owner/admin, com regras)."""
    require_company_role(actor, {CompanyRole.owner.value, CompanyRole.admin.value})
    role = CompanyRole(new_role)
    is_owner_actor = actor.company_role == CompanyRole.owner.value

    if role is CompanyRole.owner and not is_owner_actor:
        raise PermissionDenied("apenas o owner pode designar owners")
    if role is CompanyRole.admin and not is_owner_actor:
        raise PermissionDenied("apenas o owner pode designar admins")

    with SessionLocal() as db:
        target = UserRepository(db).get_by_id(target_user_id)
        if target is None or target.company_id != actor.company_id:
            raise NotFound()

        if actor.id == target_user_id:
            raise CompanyRuleError("não é possível mudar o próprio cargo")

        if target.company_role == CompanyRole.owner.value and not is_owner_actor:
            raise PermissionDenied("apenas o owner pode alterar o cargo de um owner")

        if target.company_role == CompanyRole.owner.value and role is not CompanyRole.owner:
            if _count_owners(db, actor.company_id) <= 1:
                raise CompanyRuleError("não é possível rebaixar o último owner")

        target.company_role = role.value
        membership = db.query(OrganizationMembership).filter_by(
            organization_id=actor.company_id, user_id=target.id
        ).first()
        if membership is not None:
            membership.role = role.value
        ws_memberships = (
            db.query(WorkspaceMembership)
            .join(Workspace, Workspace.id == WorkspaceMembership.workspace_id)
            .filter(
                Workspace.organization_id == actor.company_id,
                WorkspaceMembership.user_id == target.id,
            )
            .all()
        )
        for ws_membership in ws_memberships:
            ws_membership.role = (
                "admin" if role.value in {"owner", "admin"} else "member"
            )
        db.commit()
        return {
            "id": target.id,
            "email": target.email,
            "company_id": target.company_id,
            "company_role": target.company_role,
        }


def remove_member(actor: User, target_user_id: str) -> dict:
    """Remove um membro da company (owner/admin, com regras)."""
    require_company_role(actor, {CompanyRole.owner.value, CompanyRole.admin.value})
    is_owner_actor = actor.company_role == CompanyRole.owner.value

    with SessionLocal() as db:
        if actor.id == target_user_id:
            raise CompanyRuleError("não é possível remover a si mesmo")

        target = UserRepository(db).get_by_id(target_user_id)
        if target is None or target.company_id != actor.company_id:
            raise NotFound()

        if target.company_role == CompanyRole.owner.value:
            if not is_owner_actor:
                raise PermissionDenied("apenas o owner pode remover um owner")
            if _count_owners(db, actor.company_id) <= 1:
                raise CompanyRuleError("não é possível remover o último owner")

        result = {
            "id": target.id,
            "email": target.email,
            "company_id": target.company_id,
            "company_role": target.company_role,
        }
        db.query(OrganizationMembership).filter_by(
            organization_id=actor.company_id, user_id=target.id
        ).delete()
        db.query(WorkspaceMembership).filter_by(user_id=target.id).delete()
        db.delete(target)
        db.commit()
        return result