# F-020 — Tenancy API/RBAC wiring

## O que foi feito

Ligamos Organization/Workspace ao fluxo real sem quebrar a compatibilidade
legada: registro cria organização + workspace default + memberships; o usuário
passa a ter contexto de org/workspace (token e headers); projetos gravam
`organization_id`/`workspace_id`; eventos usam o escopo da organização.

Arquivos:
- `app/services/auth.py` — bootstrap de org/workspace/memberships + contexto nos tokens.
- `app/api/deps.py` — `CurrentUser` com org/workspace e validação de `X-Org-Id`/`X-Workspace-Id`.
- `app/services/project.py` + rota de projetos — projeto vinculado à org/workspace ativos.
- `app/api/routes/events.py` — eventos no escopo `organization_id`.
- `app/api/schemas/__init__.py` — `UserOut`/`ProjectOut` com org/workspace.
- `tests/tenancy/test_org_workspace_api.py`.

## Critérios de aceite

- **AC-001** — Registro cria org, workspace `default`, memberships e espelho legado; expõe ids.
  Provado por `test_register_bootstrap`.
- **AC-002** — Contexto ativo resolvido e headers validados; `/users/me` expõe org/workspace.
  Provado por `test_users_me_context_and_headers`.
- **AC-003** — Projeto grava org/workspace e listagem/get ficam escopados. Provado por
  `test_project_scoped_to_org`.
- **AC-004** — Eventos usam escopo da organização e permanecem isolados. Provado por
  `test_events_use_org_scope`.

## Validação

```bash
python -m pytest tests/tenancy/test_org_workspace_api.py -q
python -m pytest -q   # suíte completa verde
ruff check app tests/tenancy
```

## Segurança (hardening da F-020)

- Membership é a fonte de verdade: sem `OrganizationMembership` não há acesso à org.
- Workspace exige `WorkspaceMembership` quando explicitado/token; remoção revoga acesso.
- Criação de projeto usa o papel da **organização ativa** (header/token), não o legado.
- Rotas de projeto passam o `CurrentUser` ativo (escopo por org), e eventos exigem
  acesso ao projeto (org admin ou `ProjectMembership`).
- `add_company_member`, mudança de papel e remoção sincronizam memberships.

## Limitações / próximos passos

Bridge transitório: `Company` espelha `Organization` (mesmo id) para manter
`company_id` legado, e `Project.company_id` é alias. A limpeza (remoção do
espelho/colunas legadas) fica para uma spec posterior. Supabase Auth entra na
F-021; tokens de API na F-022.
