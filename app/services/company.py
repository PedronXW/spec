"""Serviço de company (empresa e membros)."""

from sqlalchemy.orm import Session

from app.db.models import User
from app.domain.enums import CompanyRole
from app.repositories.tenant import (
    MembershipRepository,
    OrganizationRepository,
    WorkspaceRepository,
)
from app.repositories.user import UserRepository
from app.services.auth import DuplicateEmailError
from app.services.rbac import NotFound, PermissionDenied, require_company_role
from app.services.security import hash_password


class CompanyRuleError(Exception):
    pass


def _create_member_in_company(
    db: Session,
    company_id: str,
    email: str,
    password: str,
    company_role: str,
) -> User:
    users = UserRepository(db)
    if users.get_by_email(email):
        raise DuplicateEmailError("email já cadastrado")
    user = users.create(email, hash_password(password), company_id, company_role)
    if OrganizationRepository(db).get(company_id) is not None:
        workspace = WorkspaceRepository(db).first_or_create_default(company_id)
        memberships = MembershipRepository(db)
        memberships.add_org(company_id, user.id, company_role)
        memberships.add_workspace(
            workspace.id,
            user.id,
            "admin" if company_role in {"owner", "admin"} else "member",
        )
    return user


def add_company_member(
    db: Session,
    actor: User,
    email: str,
    password: str,
    company_role: str,
) -> dict:
    role = CompanyRole(company_role)

    if actor.company_id is None:
        raise PermissionDenied()

    if actor.company_role not in {CompanyRole.owner.value, CompanyRole.admin.value}:
        raise PermissionDenied()

    if role is CompanyRole.owner:
        raise PermissionDenied("apenas o owner pode designar owners")

    if role is CompanyRole.admin and actor.company_role != CompanyRole.owner.value:
        raise PermissionDenied("apenas o owner pode criar admins")

    user = _create_member_in_company(db, actor.company_id, email, password, role.value)
    db.commit()
    return {
        "id": user.id,
        "email": user.email,
        "company_id": user.company_id,
        "company_role": user.company_role,
    }


def list_company_members(db: Session, actor: User) -> list[dict]:
    """Lista os membros da company (owner/admin)."""
    if actor.company_id is None:
        raise PermissionDenied()
    if actor.company_role not in {CompanyRole.owner.value, CompanyRole.admin.value}:
        raise PermissionDenied()

    users = OrganizationRepository(db).list_members(actor.company_id)
    return [
        {
            "id": u.id,
            "email": u.email,
            "company_id": u.company_id,
            "company_role": u.company_role,
        }
        for u in users
    ]


def get_company(db: Session, actor: User) -> dict:
    """Info da empresa do ator (qualquer membro autenticado)."""
    if actor.company_id is None:
        raise PermissionDenied()
    companies = OrganizationRepository(db)
    company = companies.get(actor.company_id)
    if company is None:
        raise NotFound()
    return {
        "id": company.id,
        "name": company.name,
        "members_count": companies.count_members(actor.company_id),
    }


def update_company(db: Session, actor: User, name: str) -> dict:
    """Atualiza o nome da empresa (owner/admin)."""
    require_company_role(actor, {CompanyRole.owner.value, CompanyRole.admin.value})
    companies = OrganizationRepository(db)
    company = companies.get(actor.company_id)
    if company is None:
        raise NotFound()
    company.name = name
    count = companies.count_members(actor.company_id)
    db.commit()
    return {
        "id": company.id,
        "name": company.name,
        "members_count": count,
    }


def update_member_role(
    db: Session, actor: User, target_user_id: str, new_role: str
) -> dict:
    """Muda o cargo de um membro da company (owner/admin, com regras)."""
    require_company_role(actor, {CompanyRole.owner.value, CompanyRole.admin.value})
    role = CompanyRole(new_role)
    is_owner_actor = actor.company_role == CompanyRole.owner.value

    if role is CompanyRole.owner and not is_owner_actor:
        raise PermissionDenied("apenas o owner pode designar owners")
    if role is CompanyRole.admin and not is_owner_actor:
        raise PermissionDenied("apenas o owner pode designar admins")

    target = UserRepository(db).get_by_id(target_user_id)
    if target is None or target.company_id != actor.company_id:
        raise NotFound()

    if actor.id == target_user_id:
        raise CompanyRuleError("não é possível mudar o próprio cargo")

    if target.company_role == CompanyRole.owner.value and not is_owner_actor:
        raise PermissionDenied("apenas o owner pode alterar o cargo de um owner")

    companies = OrganizationRepository(db)
    if (
        target.company_role == CompanyRole.owner.value
        and role is not CompanyRole.owner
        and companies.count_owners(actor.company_id) <= 1
    ):
        raise CompanyRuleError("não é possível rebaixar o último owner")

    target.company_role = role.value
    memberships = MembershipRepository(db)
    membership = memberships.get_org(actor.company_id, target.id)
    if membership is not None:
        membership.role = role.value
    for ws_membership in memberships.workspaces_for_user(target.id, actor.company_id):
        ws_membership.role = "admin" if role.value in {"owner", "admin"} else "member"
    db.commit()
    return {
        "id": target.id,
        "email": target.email,
        "company_id": target.company_id,
        "company_role": target.company_role,
    }


def remove_member(db: Session, actor: User, target_user_id: str) -> dict:
    """Remove um membro da company (owner/admin, com regras)."""
    require_company_role(actor, {CompanyRole.owner.value, CompanyRole.admin.value})
    is_owner_actor = actor.company_role == CompanyRole.owner.value

    if actor.id == target_user_id:
        raise CompanyRuleError("não é possível remover a si mesmo")

    target = UserRepository(db).get_by_id(target_user_id)
    if target is None or target.company_id != actor.company_id:
        raise NotFound()

    if target.company_role == CompanyRole.owner.value:
        if not is_owner_actor:
            raise PermissionDenied("apenas o owner pode remover um owner")
        if OrganizationRepository(db).count_owners(actor.company_id) <= 1:
            raise CompanyRuleError("não é possível remover o último owner")

    result = {
        "id": target.id,
        "email": target.email,
        "company_id": target.company_id,
        "company_role": target.company_role,
    }
    memberships = MembershipRepository(db)
    memberships.delete_org(actor.company_id, target.id)
    memberships.delete_workspaces_for_user(target.id)
    db.delete(target)
    db.commit()
    return result
