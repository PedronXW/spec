# F-020 — Tenancy API/RBAC wiring

## Histórias de usuário
- <U-001> **Como** novo cliente, **quero** que meu cadastro crie organização, workspace padrão e memberships, **para** já operar no modelo multi-tenant.
- <U-002> **Como** usuário com múltiplas organizações, **quero** selecionar a organização/workspace ativos por sessão, **para** ver apenas o escopo escolhido.
- <U-003> **Como** segurança, **quero** que headers de org/workspace sejam validados contra memberships, **para** impedir acesso cross-tenant.

## Critérios de aceite
- AC-001 — [U-001] Registro cria `Organization`, workspace `default`, memberships (owner/admin), espelho legado `Company` (mesmo id) e expõe `organization_id`/`workspace_id`.
- AC-002 — [U-002] `CurrentUser` resolve org/workspace ativos (token/membership) e valida `X-Org-Id`/`X-Workspace-Id`; header estrangeiro/inexistente é negado; `/users/me` expõe o contexto.
- AC-003 — [U-003] Criar projeto grava `organization_id`/`workspace_id` (e alias `company_id`) e listagem/get ficam escopados à organização ativa.
- AC-004 — [U-003] Eventos usam o escopo da organização do projeto e permanecem isolados entre tenants.

## Suposições
- A-001 — Bridge: `Company` espelha `Organization` com o mesmo id para manter `company_id` legado; limpeza fica para spec posterior. — confirmada
- A-002 — `Project.company_id` é alias transitório; `organization_id`/`workspace_id` são autoritativos. — confirmada
- A-003 — Sem header, usa org/workspace do token ou a primeira membership; headers exigem membership válida. — confirmada
- A-004 — Membros adicionados pelo endpoint legado usam fallback via `user.company_id` até o cutover completo. — confirmada
- A-005 — Tokens continuam JWT HS256; Supabase entra na F-021. — confirmada

## Perguntas em aberto
- Nenhuma.
