# F-032 — GitHub App integration

## O que foi feito

Assinatura de webhook, parse de `pull_request` e check run via GitHub App.

Arquivos:
- `app/integrations/github_app.py` — `verify_signature`, `parse_pull_request`, `GitHubAppClient`.
- `app/config/settings.py` — app id/private key/webhook secret.
- `tests/integrations/test_github_app.py`.

## Critérios de aceite

- **AC-001** — HMAC válido/inválido. Provado por `test_signature`.
- **AC-002** — Parse de PR e ações relevantes. Provado por `test_parse_pull_request`.
- **AC-003** — Check run com token/body corretos. Provado por `test_create_check_run`.
- **AC-004** — Evento inválido gera erro. Provado por `test_invalid_event_errors`.

## Validação

```bash
python -m pytest tests/integrations/test_github_app.py -q
python -m pytest -q
ruff check app tests/integrations
```
