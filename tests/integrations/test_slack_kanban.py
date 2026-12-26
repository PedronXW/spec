"""F-046: Slack e Kanban."""

import json

import httpx
import pytest

from app.integrations.kanban import KanbanError, parse_kanban_webhook
from app.integrations.slack import SlackError, SlackNotifier


def test_slack_notify():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, text="ok")

    notifier = SlackNotifier(
        "https://hooks.slack.test/x",
        http=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert notifier.notify({"status": "approved", "title": "Feature"}) is True
    body = json.loads(seen[0].content)
    assert "approved" in body["text"] and "Feature" in body["text"]


def test_slack_missing_url():
    with pytest.raises(SlackError):
        SlackNotifier("").notify({"title": "x"})


def test_kanban_parse():
    demand = parse_kanban_webhook(
        {"id": "K-1", "title": "Feature", "description": "do it"}
    )
    assert demand.external_id == "K-1"
    assert demand.title == "Feature"
    assert demand.description == "do it"


def test_kanban_invalid():
    with pytest.raises(KanbanError):
        parse_kanban_webhook({"description": "x"})
