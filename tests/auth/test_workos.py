"""F-049: WorkOS SAML SSO."""

import json
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from app.auth.workos import WorkOsClient, WorkOsError
from app.config.settings import Settings


def _settings(**overrides) -> Settings:
    values = {
        "workos_client_id": "client",
        "workos_client_secret": "secret",
        "workos_redirect_uri": "https://app.test/cb",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def _client(handler=None, **overrides) -> WorkOsClient:
    http = httpx.Client(transport=httpx.MockTransport(handler)) if handler else None
    return WorkOsClient(_settings(**overrides), http=http)


def test_authorization_url():
    url = _client().authorization_url(state="s1")
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    assert parsed.path == "/sso/authorize"
    assert params["client_id"] == ["client"]
    assert params["redirect_uri"] == ["https://app.test/cb"]
    assert params["state"] == ["s1"]
    assert params["response_type"] == ["code"]


def test_get_profile():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(
            200,
            json={
                "profile": {
                    "id": "prof_1",
                    "email": "u@acme.com",
                    "email_verified": True,
                }
            },
        )

    profile = _client(handler).get_profile("code-1")
    assert profile.subject == "prof_1"
    assert profile.email == "u@acme.com"
    assert profile.email_verified is True
    body = json.loads(seen[0].content)
    assert body["code"] == "code-1"
    assert body["grant_type"] == "authorization_code"
    assert body["client_secret"] == "secret"


def test_errors():
    with pytest.raises(WorkOsError):
        _client(workos_client_id="").authorization_url(state="s")

    def invalid(request):
        return httpx.Response(200, json={})

    with pytest.raises(WorkOsError):
        _client(invalid).get_profile("code")

    def fail(request):
        return httpx.Response(401, json={"error": "x"})

    with pytest.raises(WorkOsError):
        _client(fail).get_profile("code")
