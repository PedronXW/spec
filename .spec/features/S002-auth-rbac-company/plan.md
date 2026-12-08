# S002 — Plano

Tarefas (na worktree única da spec):

- T-DB — modelos SQLAlchemy: Company, User, ProjectMembership + enums de roles (base p/ todos ACs)
- T-AUTH — services de auth: register/login (bcrypt), JWT access+refresh, CurrentUser (AC-001, AC-002, AC-005)
- T-COMPANY — company/members + projects/{id}/members com RBAC (AC-003, AC-004)
- T-RBAC — guards `require_*` e permissões (AC-005, AC-006)
- T-MULTI — isolamento multi-tenancy (AC-007)
- T-API — rotas FastAPI + deps (CurrentUser, guards)

Dependências: T-DB → T-AUTH → T-COMPANY/T-RBAC → T-MULTI → T-API.
Paralelismo: nenhum (sequencial).