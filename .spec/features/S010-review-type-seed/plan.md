# S010 — Plano

Tarefas (na worktree única da spec):

- T-MODEL — modelo `ReviewType` + enums de severidade + schema (AC-001)
- T-SEED — service/repo de seed (6 bases, idempotente) (AC-002, AC-006)
- T-API — rotas GET/POST/PUT /review-types com RBAC (AC-003, AC-004, AC-005)

Dependências: T-MODEL → T-SEED → T-API.
Paralelismo: nenhum (sequencial).