# S008 — Plano

Tarefas (na worktree única da spec):

- T-TESTS — nó `test_author` (TestFile[] via LLM + fallback) + persist tests (AC-001)
- T-VERIFY — nó `verify` (compile + cobertura por AC) + test_results (AC-002, AC-003, AC-004)

Dependências: T-TESTS → T-VERIFY.
Paralelismo: nenhum (sequencial).