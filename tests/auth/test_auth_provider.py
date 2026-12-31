"""F-021: AuthProvider local/Supabase, verificação e vínculo de identidade."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.config import Settings, get_settings
from app.db.models import Identity, User
from app.db.session import SessionLocal
from app.main import app
from app.repositories.external.auth import (
    AuthProviderError,
    SupabaseIdentity,
    resolve_supabase_user,
    verify_supabase_token,
)

client = TestClient(app)


def _supabase_settings(**overrides) -> Settings:
    values = {
        "auth_provider": "supabase",
        "supabase_jwt_secret": "sup-secret-with-more-than-32-bytes-xyz",
        "jwt_secret": "local-secret-with-more-than-32-bytes-xyz",
        "env": "dev",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def _token(settings: Settings, **claims) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": "supa-sub-1",
        "email": "user@acme.com",
        "email_verified": True,
        "exp": now + timedelta(minutes=5),
        **claims,
    }
    return jwt.encode(
        payload, settings.supabase_jwt_secret, algorithm="HS256"
    )


def test_settings_provider_and_config():
    assert Settings(_env_file=None).auth_provider == "local"
    settings = _supabase_settings(supabase_jwt_secret="")
    with pytest.raises(AuthProviderError):
        verify_supabase_token("token", settings)


def test_verify_token():
    settings = _supabase_settings()
    identity = verify_supabase_token(_token(settings), settings)
    assert identity.subject == "supa-sub-1"
    assert identity.email == "user@acme.com"
    assert identity.email_verified is True

    other = _supabase_settings(supabase_jwt_secret="x" * 40)
    with pytest.raises(AuthProviderError):
        verify_supabase_token(_token(settings), other)

    expired = jwt.encode(
        {
            "sub": "s",
            "email": "e@acme.com",
            "email_verified": True,
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        settings.supabase_jwt_secret,
        algorithm="HS256",
    )
    with pytest.raises(AuthProviderError):
        verify_supabase_token(expired, settings)


def test_link_identity():
    with SessionLocal() as db:
        user = User(email="link@acme.com", password_hash="x")
        db.add(user)
        db.commit()
        user_id = user.id

        identity = SupabaseIdentity(
            subject="sub-link", email="link@acme.com", email_verified=True
        )
        resolved = resolve_supabase_user(db, identity)
        assert resolved.id == user_id
        again = resolve_supabase_user(db, identity)
        assert again.id == user_id
        count = db.scalar(
            select(func.count())
            .select_from(Identity)
            .where(Identity.provider == "supabase", Identity.subject == "sub-link")
        )
        assert count == 1

        with pytest.raises(AuthProviderError):
            resolve_supabase_user(
                db,
                SupabaseIdentity(
                    subject="sub-x", email="unknown@acme.com", email_verified=True
                ),
            )
        with pytest.raises(AuthProviderError):
            resolve_supabase_user(
                db,
                SupabaseIdentity(
                    subject="sub-y", email="link@acme.com", email_verified=False
                ),
            )


def _register(email: str, company: str) -> dict:
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": company},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_api_supabase_token():
    owner = _register("api-supa@acme.com", "Supabase Org")
    local_token = owner["access_token"]
    settings = _supabase_settings()
    supabase_token = _token(
        settings, sub="sub-api", email="api-supa@acme.com", email_verified=True
    )

    app.dependency_overrides[get_settings] = lambda: settings
    try:
        me = client.get(
            "/users/me", headers={"Authorization": f"Bearer {supabase_token}"}
        )
        assert me.status_code == 200, me.text
        assert me.json()["id"] == owner["user"]["id"]
        assert me.json()["organization_id"] == owner["user"]["organization_id"]

        bad = client.get(
            "/users/me", headers={"Authorization": "Bearer not-a-jwt"}
        )
        assert bad.status_code == 401

        login = client.post(
            "/auth/login",
            json={"email": "api-supa@acme.com", "password": "Str0ngPass!x"},
        )
        assert login.status_code == 409
    finally:
        app.dependency_overrides.pop(get_settings, None)

    local_me = client.get(
        "/users/me", headers={"Authorization": f"Bearer {local_token}"}
    )
    assert local_me.status_code == 200
