"""F-033: CLI v1."""

import json

import httpx

from app.cli import evidence, list_events, main, whoami


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_whoami_events_evidence():
    seen = []

    def handler(request):
        seen.append(request)
        if request.url.path == "/tokens/whoami":
            return httpx.Response(200, json={"owner_type": "user"})
        if request.url.path.endswith("/events"):
            return httpx.Response(200, json=[{"id": "e1"}])
        return httpx.Response(200, json={"run_id": "r1", "events": []})

    client = _client(handler)
    assert whoami("tok", client=client)["owner_type"] == "user"
    assert list_events("proj", "tok", run_id="r1", client=client)[0]["id"] == "e1"
    assert evidence("proj", "r1", "tok", client=client)["run_id"] == "r1"
    assert all(r.headers["authorization"] == "Bearer tok" for r in seen)
    assert seen[1].url.params["run_id"] == "r1"


def test_main_exit_codes(monkeypatch, capsys):
    def handler(request):
        return httpx.Response(200, json={"ok": True})

    client = _client(handler)
    assert main(["whoami"], client=client, env={"DP_TOKEN": "t"}) == 0
    assert json.loads(capsys.readouterr().out) == {"ok": True}

    assert main(["whoami"], client=client, env={}) == 2
    assert "token" in capsys.readouterr().err.lower()

    def fail(request):
        return httpx.Response(500, json={"detail": "boom"})

    assert main(["whoami"], client=_client(fail), env={"DP_TOKEN": "t"}) == 1


def test_token_and_base_resolution():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={})

    client = _client(handler)
    assert main(
        ["whoami", "--token", "flag-token", "--base", "http://example.test"],
        client=client,
        env={},
    ) == 0
    assert seen[0].headers["authorization"] == "Bearer flag-token"
    assert str(seen[0].url).startswith("http://example.test/")
