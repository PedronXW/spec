# S009 — Plano

Tarefas (na worktree única da spec):

- T-GITOPS — `runner/git_ops.py`: GitProvider ABC + LocalGitProvider + GitHubGitProvider + factory (AC-001)
- T-PR — nó `pr` (branch/commit/PR via provider + persist) (AC-002, AC-003, AC-004, AC-005)

Dependências: T-GITOPS → T-PR.
Paralelismo: nenhum (sequencial).