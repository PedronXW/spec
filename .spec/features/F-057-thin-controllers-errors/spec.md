# F-057 — Controllers finos e errors centralizados

## Contexto

As rotas de deliveries, events e tokens ainda continham orquestração, consultas
ORM e serialização. O objetivo é deixar controllers só com HTTP/validação,
movendo os casos de uso para services.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** rotas finas, **para** que HTTP não
  conheça ORM/repositórios.
- <U-002> **Como** mantenedor, **quero** casos de uso reutilizáveis, **para**
  testar e evoluir sem duplicar lógica.

## Critérios de aceite

- AC-001 — [U-001] `deliveries`, `events` e `tokens` passam a chamar
  `services/delivery.py`, `services/event.py` e `services/token.py`; as rotas
  não acessam DB, ORM, repositórios nem SDK.
- AC-002 — [U-002] Os novos services preservam validação, RBAC, idempotência,
  eventos e contratos de resposta existentes.
- AC-003 — [U-001] O baseline de arquitetura não tem mais
  `route_no_persistence`/`route_no_external`.
- AC-004 — [U-002] A suíte existente de deliveries/events/tokens continua verde.
- AC-005 — [U-002] `docs/features/F-057-thin-controllers-errors.md` cita os ACs.

## Suposições

- A-001 — Contratos e status codes atuais permanecem. — confirmada
- A-002 — Errors específicos podem continuar mapeados na rota nesta etapa. — confirmada
