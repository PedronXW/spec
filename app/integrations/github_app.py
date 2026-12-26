"""GitHub App: webhook signature, pull_request parsing and check runs."""

import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Any

import httpx
import jwt

from app.config.settings import Settings

RELEVANT_ACTIONS = {"opened", "synchronize", "reopened"}
API_URL = "https://api.github.com"


class GitHubAppError(Exception):
    pass


@dataclass
class PullRequestEvent:
    action: str
    repo: str
    head_sha: str
    number: int
    installation_id: int


def verify_signature(payload: bytes, signature: str | None, secret: str) -> bool:
    if not signature or not secret:
        return False
    expected = "sha256=" + hmac.new(
        secret.encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def parse_pull_request(payload: dict[str, Any]) -> PullRequestEvent | None:
    action = payload.get("action")
    if action not in RELEVANT_ACTIONS:
        return None
    try:
        return PullRequestEvent(
            action=str(action),
            repo=str(payload["repository"]["full_name"]),
            head_sha=str(payload["pull_request"]["head"]["sha"]),
            number=int(payload["pull_request"]["number"]),
            installation_id=int(payload["installation"]["id"]),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise GitHubAppError("evento pull_request inválido") from exc


class GitHubAppClient:
    def __init__(self, settings: Settings, http: httpx.Client | None = None) -> None:
        self.settings = settings
        self.http = http or httpx.Client(timeout=settings.llm_timeout_seconds)

    def _app_jwt(self) -> str:
        if not self.settings.github_app_id or not self.settings.github_app_private_key:
            raise GitHubAppError("GitHub App sem app_id/private_key")
        now = int(time.time())
        return jwt.encode(
            {
                "iat": now - 60,
                "exp": now + 540,
                "iss": self.settings.github_app_id,
            },
            self.settings.github_app_private_key,
            algorithm="RS256",
        )

    def installation_token(self, installation_id: int) -> str:
        response = self.http.post(
            f"{API_URL}/app/installations/{installation_id}/access_tokens",
            headers={
                "Authorization": f"Bearer {self._app_jwt()}",
                "Accept": "application/vnd.github+json",
            },
        )
        if response.status_code >= 400:
            raise GitHubAppError(f"falha ao obter token ({response.status_code})")
        return str(response.json()["token"])

    def create_check_run(
        self,
        *,
        installation_id: int,
        repo: str,
        head_sha: str,
        conclusion: str,
        summary: str,
        details_url: str = "",
    ) -> dict:
        token = self.installation_token(installation_id)
        response = self.http.post(
            f"{API_URL}/repos/{repo}/check-runs",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
            },
            json={
                "name": "Demand Pipeline / Smith",
                "head_sha": head_sha,
                "status": "completed",
                "conclusion": conclusion,
                "output": {
                    "title": "Smith review",
                    "summary": summary,
                    "details_url": details_url,
                },
            },
        )
        if response.status_code >= 400:
            raise GitHubAppError(f"falha ao criar check run ({response.status_code})")
        return response.json()
