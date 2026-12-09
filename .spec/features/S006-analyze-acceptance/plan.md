# S006 — Plano

Tarefas (na worktree única da spec):

- T-ANALYZE — nó `analyze` (LLM estruturado Pydantic + fallback) (AC-001)
- T-PERSIST — persistir plan/ACs na demanda + transição analyzed (AC-002, AC-003)
- T-API — GET /demands/{id} expõe plan/acceptance_criteria (AC-004)

Dependências: T-ANALYZE → T-PERSIST → T-API.
Paralelismo: nenhum (sequencial).