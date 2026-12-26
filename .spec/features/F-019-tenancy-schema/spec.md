# F-019 — Schema multi-tenant greenfield

## Histórias de usuário
- <U-001> **Como** plataforma, **quero** a hierarquia Organization → Workspace → Project, **para** isolar tenants e organizar projetos por equipe.
- <U-002> **Como** administrador, **quero** memberships por organização e workspace, **para** controlar acesso em cada nível.
- <U-003> **Como** desenvolvedor, **quero** um reset de schema seguro (dev), **para** começar greenfield sem lixo do modelo antigo.

## Critérios de aceite
- AC-001 — [U-001] Existem `organizations`, `workspaces` e `projects` com FKs (`workspace.organization_id`, `project.organization_id`, `project.workspace_id`) e slug único por escopo.
- AC-002 — [U-002] Existem `organization_memberships` e `workspace_memberships` com papéis, unicidade por usuário/escopo e integridade referencial.
- AC-003 — [U-003] `reset_schema(engine)` remove e recria o schema vazio (greenfield) em engine isolada.
- AC-004 — [U-003] O CLI de reset recusa fora de `dev` e executa em `dev` (com guarda), coberto por teste.

## Suposições
- A-001 — `Company`/`User.company_id` continuam como legado até a F-020; o schema novo coexiste. — confirmada
- A-002 — `Project.organization_id`/`workspace_id` são opcionais até o cutover da F-020. — confirmada
- A-003 — Reset apaga dados e é permitido só em dev; o banco local pode ser apagado (aprovado). — confirmada
- A-004 — `slug` é único por organização (workspace) e por workspace (projeto quando aplicável). — confirmada
- A-005 — `Base.metadata.create_all` cria as tabelas novas; sem migração de dados. — confirmada

## Perguntas em aberto
- Nenhuma.
