# S002 — Auth + RBAC + Company

Feature que estabelece autenticação e controle de acesso: JWT (access+refresh),
estrutura `Company → Users → ProjectMemberships` com roles `owner | admin |
member`, guards RBAC e isolamento multi-tenancy.

## Critérios de aceite implementados

- **AC-001** — `POST /auth/register` cria uma Company + usuário owner (senha com hash bcrypt) e retorna JWT. _(dono: T-AUTH)_
- **AC-002** — `POST /auth/login` retorna JWT access+refresh; credenciais inválidas ou email inexistente → `401`. _(dono: T-AUTH)_
- **AC-003** — `POST /company/members` (owner/admin) adiciona membro com `company_role`; apenas owner cria admins (`403` para admin tentando). _(dono: T-COMPANY)_
- **AC-004** — `POST /projects/{id}/members` (owner/admin do projeto) adiciona membro com `role`. _(dono: T-COMPANY)_
- **AC-005** — Endpoints protegidos rejeitam request sem token ou com token inválido (`401`). _(dono: T-RBAC)_
- **AC-006** — Guard `require_project_role` bloqueia ação sem o papel exigido (`403`). _(dono: T-RBAC)_
- **AC-007** — Member da Company A recebe `404` ao acessar recursos da Company B (isolamento). _(dono: T-MULTI)_

## Notas técnicas

- **JWT**: access (`jwt_expires_minutes`) + refresh (7 dias), assinados com
  `JWT_SECRET`; payload carrega `sub`, `company_id`, `company_role`, `type`.
- **bcrypt** direto (sem passlib, por incompatibilidade conhecida com bcrypt 4.x).
- **RBAC**: `require_company_role`, `require_project_role`, `can_configure_reviews`,
  `can_manage_review_types` em `app/services/rbac.py`; deps `CurrentUserDep`,
  `require_*` em `app/api/deps.py`.
- **Multi-tenancy**: resources são sempre filtrados por `company_id` do usuário
  autenticado; acesso a recurso de outra company → `404` (não revela existência).
- **DB**: modelos `Company`, `User`, `Project`, `ProjectMembership` (SQLAlchemy);
  enums `CompanyRole`/`ProjectRole`/`DemandType` como `StrEnum`.
- Testes usam SQLite em arquivo temporário (`tests/conftest.py`).
- Estrutura C-S-R: rotas em `app/api/routes/*`, services em `app/services/*`,
  repos em `app/repositories/*`.

## Ajustes do deep review (F4)

- **RBAC em `add_company_member`**: member não pode adicionar membros (403) — antes apenas owner/admin criavam admin/owner, mas member podia criar members.
- **Escalada de papel no projeto**: apenas o owner do projeto designa owners; admin limita a admin/member (403).
- **Duplicatas**: `POST /company/members` e `POST /projects/{id}/members` com registro já existente → `409` (antes viraria 500 por `IntegrityError` não tratado).
- **`expires_in`**: agora retorna segundos (`jwt_expires_minutes * 60`).
- **Timing-safe login**: email inexistente roda bcrypt dummy para evitar enumeração por tempo.
- **`payload["sub"]`** validado (token sem `sub` → 401, não 500).
- **`company_id` nulo** guardado em `create_project`/`list_projects`/`add_company_member`.
- **`hash_password`/`verify_password`** extraídos para `app/services/security.py` (removida duplicação).
- **Conftest**: força SQLite (`os.environ["DATABASE_URL"] = ...`), evitando `drop_all` em DB real.

## Verificação

- `pytest tests/` → 18 testes passando (13 da S002 + 5 da S001).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S002-auth-rbac-company` → todos os ACs PASS.

Próximas features: S003 (onboarding de projetos com scan), S004 (demandas + Celery).