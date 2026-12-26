# F-033 — CLI v1

## Histórias de usuário
- <U-001> **Como** dev/CI, **quero** um CLI para consultar contexto e evidência, **para** integrar no fluxo sem abrir a UI.
- <U-002> **Como** operador, **quero** comandos previsíveis com exit codes, **para** automação.

## Critérios de aceite
- AC-001 — [U-001] `whoami`, `events` e `evidence` chamam os endpoints corretos com Bearer token.
- AC-002 — [U-002] Saída JSON e exit codes: 0 sucesso, 1 erro HTTP, 2 uso/token ausente.
- AC-003 — [U-001] Token/base URL vêm de `DP_TOKEN`/`--token` e `DP_BASE_URL`/`--base`.

## Suposições
- A-001 — CLI usa HTTP API existente (tokens/events/evidence). — confirmada
- A-002 — Cliente httpx injetável nos testes (MockTransport). — confirmada
- A-003 — Saída JSON em stdout; erros em stderr. — confirmada
