# S012 — Plano

Tarefas (na worktree única da spec):

- T-PREVIEW — `app/preview/base.py` (PreviewProvider ABC) + `local.py` (LocalPreviewProvider) (AC-001, AC-003)
- T-API — service preview (start/stop) + rotas POST start/stop + GET expõe preview (AC-002, AC-004, AC-005, AC-006)

Dependências: T-PREVIEW → T-API.
Paralelismo: nenhum (sequencial).