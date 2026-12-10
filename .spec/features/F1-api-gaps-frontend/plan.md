# F1 — Plano

Tarefas (na worktree única da spec):

- T-CORS — Settings.cors_origins + CORSMiddleware no main.py (AC-001)
- T-ME — service + rota GET /users/me (AC-002)
- T-MEMBERS — services + rotas GET /company/members e GET /projects/{id}/members (AC-003, AC-004)

Dependências: T-CORS → T-ME → T-MEMBERS.
Paralelismo: nenhum (sequencial).