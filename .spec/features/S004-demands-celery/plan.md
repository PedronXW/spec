# S004 — Plano

Tarefas (na worktree única da spec):

- T-DEMAND — modelo `Demand`, repo, service (create/get/list) + rotas (AC-001, AC-004, AC-005, AC-006)
- T-JOB — modelo `Job`, `jobs/celery_app.py`, task `start_demand` (stub) + `POST /demands/{id}/start` (AC-002, AC-003)
- T-RBAC — permissão de acesso ao projeto (create/start; member sem acesso → 403) (base p/ AC-001/002)
- T-TEST — testes com Celery eager (AC-003)

Dependências: T-DEMAND → T-JOB → T-RBAC → T-TEST.
Paralelismo: nenhum (sequencial).