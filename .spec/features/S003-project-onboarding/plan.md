# S003 — Plano

Tarefas (na worktree única da spec):

- T-PROJ — estender `POST /projects` para persistir `ProjectConfig` (AC-001)
- T-SCAN — `projects/scanner.py`: clone (git) + scan de arquivos-chave + detecção de tipo (AC-002, AC-003, AC-006)
- T-CONFIG — rotas GET/PUT `/projects/{id}/config` + `ProjectConfig` no modelo (AC-004, AC-005)
- T-TEST — testes dos ACs (scan com repo local de teste)

Dependências: T-PROJ → T-SCAN → T-CONFIG → T-TEST.
Paralelismo: nenhum (sequencial).