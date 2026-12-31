# F-056 — UnitOfWork, repositórios de persistência e RBAC

## O que foi feito

### AC-001 — UnitOfWork
`app/db/uow.py` expõe `db` e repositórios de users, projects, review_types,
demands, jobs, organizations, companies, workspaces e memberships, com
commit/rollback/close.

### AC-002 — Serviços sem sessão/query direta
`auth`, `company`, `project`, `demand`, `review`, `preview`, `review_type`,
`pipeline`, `tokens`, `events` e `scim` não usam mais `SessionLocal` nem
`select()` direto; recebem a sessão de fora (rotas via `get_db`, worker via
`UnitOfWork`).

### AC-003 — RBAC centralizado
`app/services/rbac.py` ganhou `get_project_for_actor`,
`require_project_access` e `require_project_admin`. Serviços de projeto,
demanda, review e preview não duplicam mais `_require_project_access`.

### AC-004 — Repositórios de persistência
Novos repositórios: `tenant.py` (organization/company/workspace/membership),
`token.py`, `event.py` e `scim.py`. Tokens, event store e SCIM passam por eles.

### AC-005 — Docs e baseline
Este documento e `.architecture-baseline.txt` atualizado (violações de
`service_no_persistence` removidas; restam as dívidas de nodes/rotas para as
próximas specs).

## Validação

```bash
python -m pytest tests/test_uow_persistence.py -q
python scripts/architecture_check.py
python -m pytest -q
```
