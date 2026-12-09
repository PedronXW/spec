# S013 — Plano

Tarefas (na worktree única da spec):

- T-WORKFLOW — service review (start/approve/reject) + transições de status (AC-001, AC-003)
- T-APPROVE — approve com merge conforme merge_policy (AC-002, AC-004)
- T-API — rotas review/start|approve|reject + GET expõe review (AC-005)

Dependências: T-WORKFLOW → T-APPROVE → T-API.
Paralelismo: nenhum (sequencial).