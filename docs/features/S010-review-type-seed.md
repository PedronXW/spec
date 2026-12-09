# S010 — ReviewType + seed

Feature que introduz o modelo `ReviewType` (definição configurável de revisão
automática) com CRUD protegido e um seed idempotente dos 6 tipos base portados
do fluxo `/specs` (security, performance, correctness, quality, tests, compat).

## Critérios de aceite implementados

- **AC-001** — Modelo `ReviewType` (slug unique, name, description, prompt, blocking_severities, model, temperature, is_base, enabled) + schema. _(dono: T-MODEL)_
- **AC-002** — `POST /review-types/seed` cria os 6 ReviewTypes base (idempotente), `is_base=true`. _(dono: T-SEED)_
- **AC-003** — `GET /review-types` lista (qualquer usuário autenticado). _(dono: T-API)_
- **AC-004** — `POST /review-types` (owner/admin) cria; member → `403`. _(dono: T-API)_
- **AC-005** — `PUT /review-types/{slug}` (owner/admin) edita; member → `403`. _(dono: T-API)_
- **AC-006** — Seed é idempotente (2x não duplica). _(dono: T-SEED)_

## Notas técnicas

- **`app/domain/review.py`**: `ReviewSeverity` (critical/high/medium/low).
- **`app/db/models.py`**: `ReviewType` (tabela `review_types`).
- **`app/repositories/review_type.py`**: repo (get_by_slug, list_all, create).
- **`app/services/review_type.py`**: seed das 6 bases + CRUD; RBAC via
  `can_manage_review_types` (owner/admin).
- **`app/api/routes/review_types.py`**: rotas `/review-types`.
- **`SessionLocal`**: `expire_on_commit=False` (evita DetachedInstanceError ao
  serializar após commit).

## Verificação

- `pytest tests/` → 71 testes passando (6 novos + 65 de S001–S009).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S010-review-type-seed` → todos os ACs PASS.

Próximas features: S011 (review_battery), S012 (preview environment).