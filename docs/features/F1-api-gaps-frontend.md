# F1 — Gaps de API para o frontend

Feature que habilita o consumo da API pelo frontend React (Next.js): CORS
configurável, `GET /users/me`, `GET /company/members` e
`GET /projects/{id}/members`.

## Critérios de aceite implementados

- **AC-001** — CORS habilitado com origens configuráveis via `Settings.cors_origins` (default `localhost:3000,localhost:5173`); preflight responde com `access-control-allow-origin`. _(dono: T-CORS)_
- **AC-002** — `GET /users/me` retorna o perfil do usuário autenticado; sem token → `401`. _(dono: T-ME)_
- **AC-003** — `GET /company/members` (owner/admin) lista os membros; member → `403`. _(dono: T-MEMBERS)_
- **AC-004** — `GET /projects/{id}/members` (owner/admin do projeto) lista `[{id, email, role}]`; sem permissão → `403`; outra company → `404`. _(dono: T-MEMBERS)_

## Notas técnicas

- **`app/config/settings.py`**: novo `cors_origins` (string CSV, default dev).
- **`app/main.py`**: `CORSMiddleware` (allow_credentials, métodos/headers `*`) +
  rota `GET /users/me` (via `CurrentUserDep`).
- **`app/services/company.py`**: `list_company_members` (owner/admin).
- **`app/services/project.py`**: `list_project_members` (owner/admin, join role).
- **Rotas**: `GET /company/members` e `GET /projects/{id}/members`.
- Testes: 98 passando (4 novos + 94 existentes), ruff e mypy limpos.

## Ajustes do deep review (F4)

- **CORS fora de dev (security)**: `Settings` rejeita `CORS_ORIGINS` com
  localhost/127.0.0.1 quando `env != dev` (espelha o guard do jwt_secret).
- **N+1 eliminado**: `list_project_members` usa `member_users_with_role`
  (join único user+role).
- **Rota consistente**: `GET /projects/{id}/members` com import no topo +
  `response_model=ProjectMemberListOut`.

## Verificação

- `pytest tests/` → 99 testes passando (5 novos + 94 existentes).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict F1-api-gaps-frontend` → todos os ACs PASS.

Próximas fases: F2 (scaffold Next.js), F3 (auth NextAuth), F4 (cliente tipado), F5 (telas).