# F-046 — Integrações Slack e Kanban

## O que foi feito

Notificador Slack e parser genérico de webhook Kanban.

Arquivos:
- `app/integrations/slack.py` — `SlackNotifier`, `SlackError`.
- `app/integrations/kanban.py` — `parse_kanban_webhook`, `KanbanDemand`.
- `tests/integrations/test_slack_kanban.py`.

## Critérios de aceite

- **AC-001** — Slack posta texto; URL ausente erro. Provado por `test_slack_notify` e `test_slack_missing_url`.
- **AC-002** — Parse Kanban id/title/description. Provado por `test_kanban_parse`.
- **AC-003** — Payload inválido gera erro. Provado por `test_kanban_invalid`.

## Validação

```bash
python -m pytest tests/integrations/test_slack_kanban.py -q
python -m pytest -q
ruff check app tests/integrations
```
