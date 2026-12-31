# F-066 — Unificação de tenancy: Company em Organization

## Contexto

`Company` era uma cópia de `Organization` (mesmo id, mesmos usuários/projetos),
com repositórios e serviços duplicados. A unificação remove a entidade paralela.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** uma única entidade de tenancy, **para**
  simplificar FKs, repositórios e RBAC.
- <U-002> **Como** time, **quero** manter `company_id` na API, **para** não quebrar
  compatibilidade.

## Critérios de aceite

- AC-001 — [U-001] `Company` deixa de existir como tabela/entidade separada e
  passa a ser alias de `Organization`; FKs apontam para `organizations.id`.
- AC-002 — [U-001] Registro cria apenas `Organization` + workspace + memberships;
  não cria linha separada em `companies`.
- AC-003 — [U-001] Repositórios/serviços usam `OrganizationRepository`; aliases de
  compatibilidade mantêm imports antigos funcionando.
- AC-004 — [U-002] `company_id` continua na API e aponta para o id da organização.
- AC-005 — [U-002] `docs/features/F-066-unify-tenancy.md` cita os ACs.

## Suposições

- A-001 — Schema greenfield: não há migração de dados nesta etapa. — confirmada
- A-002 — Contratos de API mantêm `company_id` como alias de organização. — confirmada
