# F-066 — Unificação de tenancy: Company em Organization

## O que foi feito

### AC-001 — Company como alias
A tabela `companies` deixou de existir. `Company` é alias de `Organization` e as
FKs (`company_id`) apontam para `organizations.id`.

### AC-002 — Registro único
O registro cria apenas `Organization`, workspace e memberships; não há mais linha
duplicada em `companies`.

### AC-003 — Repositórios
`OrganizationRepository` absorveu contagem/listagem de membros. `CompanyRepository`
continua como alias de compatibilidade.

### AC-004 — API
`company_id` permanece nos payloads e é igual ao `organization_id`.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Validação

```bash
python -m pytest tests/test_unify_tenancy.py tests/tenancy -q
python -m pytest -q
```
