# F-056 — UnitOfWork, repositórios de persistência e RBAC

## Contexto

Serviços abriam `SessionLocal`, faziam queries/ORM direto e repetiam helpers de
acesso ao projeto. Isso viola Controller → Service → Repository e espalha
transações pela aplicação.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** uma fronteira transacional única,
  **para** que serviços não abram sessões.
- <U-002> **Como** mantenedor, **quero** repositórios de persistência e RBAC
  centralizado, **para** eliminar duplicação e acesso direto ao ORM.

## Critérios de aceite

- AC-001 — [U-001] `UnitOfWork` expõe sessão e repositórios (users, projects,
  review_types, demands, jobs, organizations, companies, workspaces,
  memberships) e controla commit/rollback/close.
- AC-002 — [U-001] Serviços deixam de importar/usar `SessionLocal` e não
  executam queries/ORM direto; a sessão vem de fora.
- AC-003 — [U-002] `rbac.require_project_access`/`require_project_admin` são a
  fonte única de acesso a projeto; serviços não duplicam `_require_project_access`.
- AC-004 — [U-002] Persistência de tenant, token, evento e SCIM passa por
  repositórios dedicados.
- AC-005 — [U-002] `docs/features/F-056-persistence-uow-rbac.md` cita os ACs e o
  baseline de arquitetura é atualizado.

## Suposições

- A-001 — Pipeline nodes continuam com acesso direto nesta etapa; a remoção
  completa fica na spec do pipeline. — confirmada
- A-002 — Contratos públicos da API não mudam. — confirmada
