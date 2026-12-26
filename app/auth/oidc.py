"""OIDC SSO por organização."""

from dataclasses import dataclass
from urllib.parse import urlencode

import httpx
import jwt


class OidcError(Exception):
    pass


@dataclass
class OidcConnection:
    organization_id: str
    issuer: str
    client_id: str
    client_secret: str
    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str = ""
    scopes: str = "openid email profile"


@dataclass
class OidcIdentity:
    subject: str
    email: str = ""
    email_verified: bool = False


def authorization_url(
    connection: OidcConnection, redirect_uri: str, state: str
) -> str:
    if not connection.authorization_endpoint or not connection.client_id:
        raise OidcError("conexão OIDC incompleta")
    query = urlencode(
        {
            "client_id": connection.client_id,
            "response_type": "code",
            "scope": connection.scopes,
            "redirect_uri": redirect_uri,
            "state": state,
        }
    )
    return f"{connection.authorization_endpoint}?{query}"


def exchange_code(
    connection: OidcConnection,
    code: str,
    redirect_uri: str,
    http: httpx.Client | None = None,
) -> dict:
    if not connection.token_endpoint or not connection.client_id:
        raise OidcError("conexão OIDC incompleta")
    client = http or httpx.Client(timeout=30)
    response = client.post(
        connection.token_endpoint,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": connection.client_id,
            "client_secret": connection.client_secret,
            "redirect_uri": redirect_uri,
        },
        headers={"Accept": "application/json"},
    )
    if response.status_code >= 400:
        raise OidcError(f"token endpoint respondeu {response.status_code}")
    body = response.json()
    if not body.get("id_token"):
        raise OidcError("resposta sem id_token")
    return body


def verify_id_token(
    id_token: str,
    connection: OidcConnection,
    *,
    key=None,
    algorithms: list[str] | None = None,
) -> OidcIdentity:
    try:
        if key is not None:
            payload = jwt.decode(
                id_token,
                key,
                algorithms=algorithms or ["HS256"],
                audience=connection.client_id,
                issuer=connection.issuer,
            )
        else:
            if not connection.jwks_uri:
                raise OidcError("jwks_uri não configurado")
            from jwt import PyJWKClient

            signing = PyJWKClient(connection.jwks_uri).get_signing_key_from_jwt(
                id_token
            )
            payload = jwt.decode(
                id_token,
                signing.key,
                algorithms=["RS256", "ES256"],
                audience=connection.client_id,
                issuer=connection.issuer,
            )
    except jwt.ExpiredSignatureError as exc:
        raise OidcError("id_token expirado") from exc
    except jwt.InvalidTokenError as exc:
        raise OidcError("id_token inválido") from exc

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise OidcError("id_token sem subject")
    return OidcIdentity(
        subject=subject,
        email=str(payload.get("email") or ""),
        email_verified=bool(payload.get("email_verified", False)),
    )
