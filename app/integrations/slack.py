"""Notificações Slack via webhook."""

import httpx


class SlackError(Exception):
    pass


class SlackNotifier:
    def __init__(self, webhook_url: str, http: httpx.Client | None = None) -> None:
        self.webhook_url = webhook_url
        self.http = http or httpx.Client(timeout=30)

    def notify(self, event: dict) -> bool:
        if not self.webhook_url:
            raise SlackError("webhook do Slack não configurado")
        status = str(event.get("status", "event"))
        title = str(event.get("title", ""))
        response = self.http.post(
            self.webhook_url, json={"text": f"[{status}] {title}".strip()}
        )
        if response.status_code >= 400:
            raise SlackError(f"slack respondeu {response.status_code}")
        return True
