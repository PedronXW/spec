"""SAML SSO via WorkOS."""

from dataclasses import dataclass
from urllib.parse import urlencode

import httpx

from app.config.settings import Settings

AUTHORIZE_URL = "https://api.workos.com/sso/authorize"
TOKEN_URL = "https://api.workos.com/sso/token"


class WorkOsError(Exception):
    pass


@dataclass
class WorkOsProfile:
    subject: str
    email: str = ""
    email_verified: bool = False


class WorkOsClient:
    def __init__(self, settings: Settings, http: httpx.Client | None = None) -> None:
        self.settings = settings
        self.http = http or httpx.Client(timeout=settings.llm_timeout_seconds)

    def _redirect_uri(self, redirect_uri: str | None) -> str:
        value = redirect_uri or self.settings.workos_redirect_uri
        if not value:
            raise WorkOsError("redirect_uri não configurado")
        return value

    def authorization_url(
        self, *, state: str, redirect_uri: str | None = None
    ) -> str:
        if not self.settings.workos_client_id:
            raise WorkOsError("workos_client_id não configurado")
        query = urlencode(
            {
                "client_id": self.settings.workos_client_id,
                "redirect_uri": self._redirect_uri(redirect_uri),
                "response_type": "code",
                "state": state,
            }
        )
        return f"{AUTHORIZE_URL}?{query}"

    def get_profile(
        self, code: str, *, redirect_uri: str | None = None
    ) -> WorkOsProfile:
        if not self.settings.workos_client_id or not self.settings.workos_client_secret:
            raise WorkOsError("workos client_id/secret não configurados")
        response = self.http.post(
            TOKEN_URL,
            json={
                "client_id": self.settings.workos_client_id,
                "client_secret": self.settings.workos_client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": self._redirect_uri(redirect_uri),
            },
        )
        if response.status_code >= 400:
            raise WorkOsError(f"workos respondeu {response.status_code}")
        profile = (response.json() or {}).get("profile")
        if not isinstance(profile, dict) or not profile.get("id"):
            raise WorkOsError("resposta sem profile")
        return WorkOsProfile(
            subject=str(profile["id"]),
            email=str(profile.get("email") or ""),
            email_verified=bool(profile.get("email_verified", False)),
        )
