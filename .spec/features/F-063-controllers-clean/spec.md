# F-063 — Controllers e erros sem ruído

## Contexto

As rotas ainda repetiam `try/except` para `PermissionDenied`/`NotFound` mesmo
com handlers globais no FastAPI.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** controllers sem tratamento redundante,
  **para** que o fluxo HTTP fique legível.
- <U-002> **Como** time, **quero** erros de RBAC mapeados em um único lugar.

## Critérios de aceite

- AC-001 — [U-001] Rotas não possuem mais blocos `try/except` cujo único efeito
  é relançar `PermissionDenied`/`NotFound`.
- AC-002 — [U-001] Exceções de negócio específicas continuam mapeadas na rota.
- AC-003 — [U-002] `NotFound`/`PermissionDenied` continuam retornando 404/403
  via handlers globais.
- AC-004 — [U-001] Suíte de auth/projects/demands/review continua verde.
- AC-005 — [U-002] `docs/features/F-063-controllers-clean.md` cita os ACs.

## Suposições

- A-001 — A limpeza não altera status codes nem contratos. — confirmada
