# S007 — Plano

Tarefas (na worktree única da spec):

- T-SANDBOX — `runner/sandbox.py`: `SandboxProvider` (ABC) + `LocalSandboxProvider` (AC-002)
- T-IMPLEMENT — nó `implement` (LLM FileChange[] + fallback) + persist implementation (AC-001, AC-003, AC-004)

Dependências: T-SANDBOX → T-IMPLEMENT.
Paralelismo: nenhum (sequencial).