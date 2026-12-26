"""F-019: schema greenfield Organization -> Workspace -> Project."""

from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.config.settings import Settings
from app.db.models import (
    Company,
    Organization,
    OrganizationMembership,
    Project,
    User,
    Workspace,
    WorkspaceMembership,
)
from app.db.reset import reset_schema
from app.db.session import Base, SessionLocal


def test_organizations_workspaces_projects():
    with SessionLocal() as db:
        company = Company(name="Legacy")
        organization = Organization(name="Acme", slug="acme")
        db.add_all([company, organization])
        db.flush()
        workspace = Workspace(
            organization_id=organization.id, name="Core", slug="core"
        )
        db.add(workspace)
        db.flush()
        project = Project(
            company_id=company.id,
            name="API",
            repo_url="local://api",
            organization_id=organization.id,
            workspace_id=workspace.id,
        )
        db.add(project)
        db.commit()

        stored = db.get(Project, project.id)
        assert stored is not None
        assert stored.organization_id == organization.id
        assert stored.workspace_id == workspace.id
        assert stored.workspace.organization_id == organization.id

        duplicate = Workspace(
            organization_id=organization.id, name="Core2", slug="core"
        )
        db.add(duplicate)
        try:
            db.commit()
            raise AssertionError("slug duplicado deveria falhar")
        except IntegrityError:
            db.rollback()


def test_memberships():
    with SessionLocal() as db:
        organization = Organization(name="Acme", slug="acme")
        db.add(organization)
        db.flush()
        workspace = Workspace(
            organization_id=organization.id, name="Core", slug="core"
        )
        user = User(email="member@acme.com", password_hash="x")
        db.add_all([workspace, user])
        db.flush()

        org_membership = OrganizationMembership(
            organization_id=organization.id, user_id=user.id, role="owner"
        )
        ws_membership = WorkspaceMembership(
            workspace_id=workspace.id, user_id=user.id, role="admin"
        )
        db.add_all([org_membership, ws_membership])
        db.commit()

        assert db.get(OrganizationMembership, org_membership.id).role == "owner"
        assert db.get(WorkspaceMembership, ws_membership.id).role == "admin"

        db.add(
            OrganizationMembership(
                organization_id=organization.id, user_id=user.id, role="member"
            )
        )
        try:
            db.commit()
            raise AssertionError("membership duplicada deveria falhar")
        except IntegrityError:
            db.rollback()


def test_reset_schema():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    session.add(Organization(name="Acme", slug="acme"))
    session.commit()
    assert session.query(Organization).count() == 1

    reset_schema(engine)

    session = sessionmaker(bind=engine)()
    assert "organizations" in inspect(engine).get_table_names()
    assert session.query(Organization).count() == 0


def test_reset_guard(monkeypatch):
    from app.db import reset as module

    monkeypatch.setattr(
        module,
        "get_settings",
        lambda: Settings(
            _env_file=None,
            env="staging",
            jwt_secret="x" * 40,
            cors_origins="https://example.com",
        ),
    )
    try:
        module.reset_database()
        raise AssertionError("reset deveria recusar fora de dev")
    except RuntimeError:
        pass

    called = []
    monkeypatch.setattr(
        module, "get_settings", lambda: Settings(_env_file=None, env="dev")
    )
    monkeypatch.setattr(module, "reset_schema", lambda engine: called.append(engine))
    module.reset_database()
    assert called
