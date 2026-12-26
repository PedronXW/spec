"""F-048: OIDC SSO."""

import json
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import jwt
import pytest

from app.auth.oidc import (
    OidcConnection,
    OidcError,
    authorization_url,
    exchange_code,
    verify_id_token,
)


def _conn() -> OidcConnection:
    return OidcConnection(
        organization_id="org",
        issuer="https://idp.test",
        client_id="client",
        client_secret="secret",
        authorization_endpoint="https://idp.test/authorize",
        token_endpoint="https://idp.test/token",
        jwks_uri="https://idp.test/jwks",
    )


def test_authorization_url():
    url = authorization_url(_conn(), "https://app.test/cb", "state-1")
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    assert parsed.path == "/authorize"
    assert params["client_id"] == ["client"]
    assert params["redirect_uri"] == ["https://app.test/cb"]
    assert params["state"] == ["state-1"]
    assert params["response_type"] == ["code"]
    assert "openid" in params["scope"][0]


def test_exchange_code():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"id_token": "t"})

    out = exchange_code(
        _conn(),
        "code-1",
        "https://app.test/cb",
        http=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert out["id_token"] == "t"
    body = parse_qs(seen[0].content.decode())
    assert body["code"] == ["code-1"]
    assert body["client_id"] == ["client"]
    assert body["grant_type"] == ["authorization_code"]


def _token(conn: OidcConnection, **claims) -> str:
    payload = {
        "sub": "u1",
        "email": "u@acme.com",
        "email_verified": True,
        "aud": conn.client_id,
        "iss": conn.issuer,
        "exp": datetime.now(UTC) + timedelta(minutes=5),
        **claims,
    }
    return jwt.encode(payload, "hs-secret", algorithm="HS256")


def test_verify_id_token():
    conn = _conn()
    identity = verify_id_token(
        _token(conn), conn, key="hs-secret", algorithms=["HS256"]
    )
    assert identity.subject == "u1"
    assert identity.email == "u@acme.com"
    assert identity.email_verified is True

    with pytest.raises(OidcError):
        verify_id_token(
            _token(conn, aud="other"), conn, key="hs-secret", algorithms=["HS256"]
        )

    expired = jwt.encode(
        {
            "sub": "u1",
            "aud": conn.client_id,
            "iss": conn.issuer,
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        "hs-secret",
        algorithm="HS256",
    )
    with pytest.raises(OidcError):
        verify_id_token(expired, conn, key="hs-secret", algorithms=["HS256"])
