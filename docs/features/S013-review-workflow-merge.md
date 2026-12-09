# S013 — Review workflow + UI + merge configurável

Feature que fecha o ciclo de revisão humana: iniciar revisão (`in_review` +
auto-start do preview), aprovar (com merge conforme `merge_policy`) e rejeitar
(com feedback). O estado é exposto via API/JSON.

## Critérios de aceite implementados

- **AC-001** — `POST /demands/{id}/review/start` (member) → `in_review` + auto-inicia preview. _(dono: T-WORKFLOW)_
- **AC-002** — `POST /demands/{id}/review/approve` → `approved`; merge `auto`/`manual` conforme `merge_policy`. _(dono: T-APPROVE)_
- **AC-003** — `POST /demands/{id}/review/reject` com feedback → `rejected`. _(dono: T-REJECT)_
- **AC-004** — `ProjectConfig.merge_policy` decide merge no approve. _(dono: T-APPROVE)_
- **AC-005** — `GET /demands/{id}` expõe `review` (status, verdict, merge_result). _(dono: T-API)_

## Notas técnicas

- **`app/services/review.py`**: `start_review` (valida `reviewed`, → `in_review`,
  auto-start preview), `approve_review` (valida `in_review`, → `approved`,
  merge conforme `merge_policy`), `reject_review` (→ `rejected` + feedback).
  `ReviewStateError` → 409 em transições inválidas.
- **Merge `auto`**: v1 registra `merge_result: "auto"` (simulação via
  LocalGitProvider); merge real de PR fica para evolução.
- **Rotas**: `review/start`, `review/approve`, `review/reject` em
  `app/api/routes/demands.py`; schema `RejectReviewRequest`.
- **Modelo `Demand`**: coluna `review` (JSON).
- **Transições**: `reviewed → in_review → approved|rejected`.

## Ajustes do deep review (F4)

- **merge_policy**: lido via `ProjectRepository.ensure_config` (garante config
  existente; projeto ausente → `NotFound`).
- **Feedback do reject**: strip + `max_length=2000` (rejeita whitespace-only).

## Verificação

- `pytest tests/` → 91 testes passando (6 novos + 85 de S001–S012).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S013-review-workflow-merge` → todos os ACs PASS.

Com esta feature, o roadmap S001–S013 está completo.