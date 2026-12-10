# F1 — Gaps de API para o frontend

## Histórias de usuário
- U-001 — **Como** o frontend React (Next.js), **quero** que o backend permita requisições cross-origin (CORS), **para** consumir a API de um servidor em porta diferente.
- U-002 — **Como** um usuário logado, **quero** obter meu perfil (`GET /users/me`), **para** o frontend exibir/validar a sessão sem depender só do JWT.
- U-003 — **Como** um owner/admin, **quero** listar os membros da minha company (`GET /company/members`), **para** gerir acessos no painel.
- U-004 — **Como** um owner/admin do projeto, **quero** listar os membros de um projeto (`GET /projects/{id}/members`), **para** gerir acessos por projeto no painel.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] O app FastAPI habilita CORS com origens configuráveis via env (`cors_origins`, default localhost:3000/5173); `OPTIONS` preflight respondido corretamente.
- AC-002 — [U-002] `GET /users/me` retorna o perfil do usuário autenticado (id, email, company_id, company_role); sem token → `401`.
- AC-003 — [U-003] `GET /company/members` (owner/admin) lista os membros da company; member → `403`.
- AC-004 — [U-004] `GET /projects/{id}/members` (owner/admin do projeto) lista os membros com `role`; sem permissão → `403`; outra company → `404`.

## Suposições
- A-001 — CORS é habilitado para todos os métodos/headers com credenciais; origens vêm de `Settings.cors_origins` (lista, default dev). — confirmada
- A-002 — `GET /company/members` usa o mesmo RBAC do POST (owner/admin). — confirmada
- A-003 — `GET /projects/{id}/members` retorna `[{id, email, role}]` (join user). — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: sem paginação na v1 (listas pequenas). — confirmada