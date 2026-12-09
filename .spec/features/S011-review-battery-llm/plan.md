# S011 — Plano

Tarefas (na worktree única da spec):

- T-BATTERY — nó `review_battery` (carrega ReviewTypes, executa LLM por tipo, persiste) (AC-001)
- T-BATTERY — consolidação de veredito + transições (AC-002, AC-003)
- T-API — GET /demands/{id} expõe review_results (AC-004)

Dependências: T-BATTERY → T-API.
Paralelismo: nenhum (sequencial).