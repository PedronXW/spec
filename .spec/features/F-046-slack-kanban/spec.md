# F-046 — Integrações Slack e Kanban

## Histórias de usuário
- <U-001> **Como** operador, **quero** notificar eventos no Slack, **para** acompanhar entregas.
- <U-002> **Como** plataforma, **quero** importar demandas de um webhook Kanban, **para** criar demandas.

## Critérios de aceite
- AC-001 — [U-001] SlackNotifier posta mensagem com texto do evento; URL ausente gera erro.
- AC-002 — [U-002] `parse_kanban_webhook` extrai external_id/title/description.
- AC-003 — [U-002] Payload sem id/title gera `KanbanError`.

## Suposições
- A-001 — Slack via webhook URL; httpx mock nos testes. — confirmada
- A-002 — Kanban genérico (id/title/description). — confirmada
- A-003 — Sem credenciais reais nesta spec. — confirmada
