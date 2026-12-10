"""Serviço de company (membros)."""

from app.db.models import User
from app.db.session import SessionLocal
from app.domain.enums import CompanyRole
from app.repositories.user import UserRepository
from app.services.auth import DuplicateEmailError
from app.services.rbac import PermissionDenied
from app.services.security import hash_password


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
    return users.create(email, hash_password(password), company_id, company_role)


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
    from sqlalchemy import select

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