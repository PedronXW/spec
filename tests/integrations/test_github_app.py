"""F-032: GitHub App (assinatura, parse, check run)."""

import hashlib
import hmac
import json

import httpx
import pytest

from app.config.settings import Settings
from app.integrations.github_app import (
    GitHubAppClient,
    GitHubAppError,
    parse_pull_request,
    verify_signature,
)


def _settings() -> Settings:
    return Settings(
        _env_file=None,
        github_app_id=123,
        github_app_private_key="key",
        github_webhook_secret="secret",
    )


def _payload(action="opened") -> dict:
    return {
        "action": action,
        "pull_request": {"number": 7, "head": {"sha": "abc"}},
        "repository": {"full_name": "acme/repo"},
        "installation": {"id": 99},
    }


def test_signature():
    body = json.dumps(_payload()).encode()
    signature = "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
    assert verify_signature(body, signature, "secret") is True
    assert verify_signature(body, signature, "other") is False
    assert verify_signature(body, None, "secret") is False


def test_parse_pull_request():
    event = parse_pull_request(_payload())
    assert event is not None
    assert event.repo == "acme/repo"
    assert event.head_sha == "abc"
    assert event.number == 7
    assert event.installation_id == 99
    assert parse_pull_request(_payload("closed")) is None
    with pytest.raises(GitHubAppError):
        parse_pull_request({"action": "opened"})


def test_create_check_run():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(200, json={"token": "token-1"})
        return httpx.Response(201, json={"id": 1})

    client = GitHubAppClient(
        _settings(), http=httpx.Client(transport=httpx.MockTransport(handler))
    )
    client._app_jwt = lambda: "app-jwt"  # type: ignore[method-assign]
    out = client.create_check_run(
        installation_id=99,
        repo="acme/repo",
        head_sha="abc",
        conclusion="success",
        summary="ok",
    )
    assert out["id"] == 1
    assert seen[0].url.path == "/app/installations/99/access_tokens"
    assert seen[0].headers["authorization"] == "Bearer app-jwt"
    check = seen[1]
    assert check.url.path == "/repos/acme/repo/check-runs"
    assert check.headers["authorization"] == "Bearer token-1"
    body = json.loads(check.content)
    assert body["name"] == "Demand Pipeline / Smith"
    assert body["head_sha"] == "abc"
    assert body["conclusion"] == "success"
    assert body["output"]["summary"] == "ok"


def test_invalid_event_errors():
    with pytest.raises(GitHubAppError):
        parse_pull_request({"action": "opened", "pull_request": {}})
