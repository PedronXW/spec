# F-062 — Remoção de wrappers e duplicatas

## Contexto

Após a reorganização, ainda restam arquivos que só reexportam/delegam e uma
duplicata de repositório. O objetivo é remover o ruído sem mudar comportamento.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** menos indireções, **para** reduzir a
  complexidade de navegação.
- <U-002> **Como** time, **quero** erros e persistência do pipeline em um único
  lugar, **para** evitar duplicação.

## Critérios de aceite

- AC-001 — [U-001] Remover `repositories/company.py`, `pipeline/persistence.py`,
  `domain/errors.py` e `api/routes/errors.py`.
- AC-002 — [U-002] Nodes usam `pipeline_data.update_status`; `ScanError` vive em
  `services/errors.py`.
- AC-003 — [U-002] Rotas deixam de usar `raise_rbac_error`/try-except repetido;
  handlers globais cobrem `NotFound`/`PermissionDenied`.
- AC-004 — [U-001] Remover dependências não usadas `typer` e `alembic`.
- AC-005 — [U-002] `docs/features/F-062-remove-wrappers.md` cita os ACs.

## Suposições

- A-001 — Contratos/status HTTP atuais permanecem. — confirmada
- A-002 — A unificação maior de tenancy/LLM fica para specs seguintes. — confirmada
