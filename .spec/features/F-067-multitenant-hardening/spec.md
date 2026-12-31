# F-067 — Endurecimento multitenant por empresa

## Contexto

Cada `Organization` é uma empresa/tenant. Após a unificação, `Project` tinha
`company_id` e `organization_id` duplicados, permitindo divergência de tenant.

## Histórias de usuário

- <U-001> **Como** operador SaaS, **quero** isolamento rígido entre empresas,
  **para** que dados de um tenant nunca vazem para outro.
- <U-002> **Como** mantenedor, **quero** uma única coluna de tenant, **para**
  eliminar inconsistência.

## Critérios de aceite

- AC-001 — [U-002] `Project` usa apenas `company_id` como FK de tenant; a coluna
  `organization_id` é removida e a API continua expondo `organization_id` como
  alias de `company_id`.
- AC-002 — [U-001] Criação de projeto garante que `workspace` pertence à mesma
  empresa.
- AC-003 — [U-001] Empresas distintas não acessam/listam projetos, demandas,
  eventos nem review types umas das outras.
- AC-004 — [U-001] Testes de tenancy e suíte completa continuam verdes.
- AC-005 — [U-002] `docs/features/F-067-multitenant-hardening.md` cita os ACs.

## Suposições

- A-001 — `company_id` é a coluna canônica e equivale ao id da Organization. — confirmada
- A-002 — Um usuário pode ter memberships em mais de uma empresa; a empresa ativa
  vem do JWT/headers/membership. — confirmada
