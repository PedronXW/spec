# F-019 — Schema multi-tenant greenfield

## O que foi feito

Introduzimos a hierarquia `Organization → Workspace → Project`, memberships por
nível e um reset greenfield seguro (dev). O schema antigo (`Company`) permanece
como legado até a F-020.

Arquivos:
- `app/db/models.py` — `Organization`, `Workspace`, `OrganizationMembership`,
  `WorkspaceMembership`; `Project.organization_id`/`workspace_id`.
- `app/domain/enums.py` — `OrganizationRole`, `WorkspaceRole`.
- `app/db/reset.py` — `reset_schema` e `reset_database` (guard dev).
- `scripts/reset_db.py` — CLI de reset.
- `tests/tenancy/test_tenancy_schema.py`.

## Critérios de aceite

- **AC-001** — Organizações, workspaces e projetos com FKs e slug único por escopo.
  Provado por `test_organizations_workspaces_projects`.
- **AC-002** — Memberships de org/workspace com papéis e unicidade. Provado por
  `test_memberships`.
- **AC-003** — `reset_schema` remove e recria schema vazio. Provado por
  `test_reset_schema`.
- **AC-004** — CLI recusa fora de dev e executa em dev. Provado por
  `test_reset_guard`.

## Validação

```bash
python -m pytest tests/tenancy/test_tenancy_schema.py -q
python -m pytest -q          # suíte completa verde
ruff check app tests/tenancy scripts/reset_db.py
```

## Limitações / próximos passos

O cutover de `Company`/`company_id` para Organization/Workspace, a atualização de
rotas/RBAC e o reset efetivo do banco dev ficam para a F-020.
