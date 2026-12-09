# S010 — ReviewType + seed

## Histórias de usuário
- U-001 — **Como** um owner/admin, **quero** que exista um modelo `ReviewType` (slug, nome, descrição, prompt, severidades bloqueantes, etc.) persistido, **para** compor a bateria de revisões automáticas (S011).
- U-002 — **Como** um owner, **quero** um **seed** que crie os 6 ReviewTypes base (portados do fluxo `/specs`: security, performance, correctness, quality, tests, compat), **para** que novas companies/projetos tenham revisões prontas.
- U-003 — **Como** um owner/admin, **quero** listar/criar/editar ReviewTypes (CRUD protegido por `review:type_manage`), **para** customizar a bateria.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] Modelo `ReviewType` (slug unique, name, description, prompt, blocking_severities, model, temperature, is_base, enabled) + schema.
- AC-002 — [U-002] `POST /review-types/seed` cria os 6 ReviewTypes base (idempotente) e marca `is_base=true`.
- AC-003 — [U-001/3] `GET /review-types` lista os ReviewTypes (qualquer usuário autenticado).
- AC-004 — [U-003] `POST /review-types` (owner/admin) cria um novo ReviewType; member → `403`.
- AC-005 — [U-003] `PUT /review-types/{slug}` (owner/admin) edita; member → `403`.
- AC-006 — [U-001] Seed é idempotente (rodar 2x não duplica).

## Suposições
- A-001 — `ReviewType` é global por instalação (não por company) na v1; futuramente por-company. — confirmada
- A-002 — `review:type_manage` = owner/admin da company (helper `can_manage_review_types`). — confirmada
- A-003 — Os 6 base slugs: `security`, `performance`, `correctness`, `quality`, `tests`, `compat`. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: seed roda manualmente via endpoint (não no boot); onboarding/`ProjectConfig` seleciona quais tipos em fases futuras. — confirmada