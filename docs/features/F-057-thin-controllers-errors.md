# F-057 — Controllers finos e errors centralizados

## O que foi feito

### AC-001 — Rotas finas
`deliveries`, `events` e `tokens` agora chamam `services/delivery.py`,
`services/event.py` e `services/token.py`. As rotas não importam DB, ORM,
repositórios nem SDK externo.

### AC-002 — Casos de uso preservados
Os services usam `require_project_access`, repositórios de token/projeto e o
event store existente, preservando RBAC, idempotência, eventos e payloads.

### AC-003 — Baseline limpo nas rotas
O `.architecture-baseline.txt` não possui mais entradas `route_no_persistence`
nem `route_no_external`.

### AC-004 — Suíte verde
Testes de deliveries, events, tokens, CLI e integrações continuam passando.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Validação

```bash
python -m pytest tests/test_thin_controllers.py tests/test_delivery_api.py tests/test_api_gaps.py -q
python scripts/architecture_check.py
```
