# F-067 — Endurecimento multitenant por empresa

## O que foi feito

### AC-001 — Uma coluna de tenant
`Project.organization_id` foi removido. `Project.company_id` é a FK canônica
para `organizations.id`; a API continua retornando `organization_id` como alias.

### AC-002 — Workspace coerente
A criação de projeto valida que o `workspace_id` pertence à mesma empresa do ator.

### AC-003 — Isolamento
Adicionados testes multitenant cobrindo empresas distintas em projetos, demandas,
eventos e review types (404/ausência em listagens).

### AC-004 — Suíte
Tenancy, delivery, projetos e suíte completa continuam verdes.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Validação

```bash
python -m pytest tests/test_multitenant_isolation.py tests/tenancy -q
python -m pytest -q
```
