# F-005 — Revisões por projeto (escopo empresa)

Refactor da configuração de revisões: o campo `ProjectConfig.process_spec`
(texto único por projeto) é substituído por uma **seleção de revisões** por
projeto, escolhidas de um catálogo de `ReviewType` **escopado por empresa**.
Além disso, o campo morto `ProjectConfig.battery_level` é removido.

## Critérios de aceite implementados

- **AC-001** — `ReviewType` ganha `company_id` (FK `companies`); o seed cria as 6 bases por empresa e o CRUD lista/cria/edita apenas revisões da empresa do ator. _(dono: T-REVIEW)_
- **AC-002** — `ProjectConfig.process_spec` (texto único) é substituído por `review_slugs` (lista de refs a `ReviewType` da mesma empresa) que o projeto aplica. _(dono: T-CONFIG)_
- **AC-003** — `ProjectConfig.battery_level` é removido em model, schema, service e frontend. _(dono: T-CONFIG)_
- **AC-004** — O nó `review_battery` roda apenas as revisões selecionadas pelo projeto (não `list_all()` global), consolidando o veredito sobre esse subconjunto. _(dono: T-BATTERY)_
- **AC-005** — `GET/PUT /projects/{id}/config` expõe e atualiza a seleção de revisões do projeto; frontend do projeto refletido. _(dono: T-CONFIG)_

## Notas técnicas

- **`app/db/models.py`**:
  - `ProjectConfig`: remove `process_spec` e `battery_level`; adiciona `review_slugs` (JSON, default `[]`).
  - `ReviewType`: adiciona `company_id` (FK `companies`, nullable=False, index) e unique composto `uq_review_type_company_slug` (company_id, slug) no lugar do `unique=True` global de `slug`.
- **`app/repositories/review_type.py`**: métodos `get_by_slug(company_id, slug)` e `list_all(company_id)`.
- **`app/services/review_type.py`**: `seed_base_reviews(company_id)`, `list_review_types(company_id)`, `create/update` usam `actor.company_id`.
- **`app/api/routes/review_types.py`**: `_out` inclui `company_id`; seed/CRUD filtram por `current.user.company_id`.
- **`app/services/project.py`**: `_config_out` expõe `review_slugs`; `get_project_config` preenche o default (6 bases da empresa) quando `review_slugs` vazio; `update_project_config` aceita `review_slugs`.
- **`app/pipeline/nodes/knowledge.py`**: injeta `review_slugs` no lugar de `process_spec` (default = 6 bases da empresa).
- **`app/pipeline/nodes/review_battery.py`**: `_selected_review_types(state)` filtra por `review_slugs` do conhecimento (escopo `state.company_id`) e `enabled`; remove `list_all()` global.
- **Frontend**: `types.ts` (`ProjectConfig.review_slugs`, `ReviewType.company_id`), `endpoints.ts` (`UpdateConfigPayload.review_slugs`), página do projeto (checkbox de revisões no lugar de textarea `process_spec` + select `battery_level`), página da demanda (exibe `review_slugs`).

## Ajustes do deep review (F4)

- **`[]` vs "não configurado" (high)**: `review_slugs=None` significa "usar as
  revisões habilitadas da empresa"; `[]` significa "nenhuma revisão" (seleção
  explícita válida). Antes `[]` era tratado como não-configurado e caía no
  catálogo completo.
- **Sessão aninhada/duplicação (perf/quality)**: `_default_review_slugs` duplicado
  removido; `ReviewTypeRepository.list_slugs(company_id, enabled_only)` é a única
  fonte; `get_project_config`/`knowledge` reusam a sessão já aberta.
- **Validação de `review_slugs` (security/correctness)**: PUT rejeita (422) slugs
  desconhecidos ou de outra empresa (`InvalidReviewSlugsError`).
- **GET sem side-effect**: `get_project_config` não persiste mais o default.
- **Ordem determinística**: `review_battery` preserva a ordem de `review_slugs`
  (antes iterava um `set`).
- **Docstrings/design**: `knowledge.py` e `DESIGN.md` atualizados (remoção de
  `process_spec` residual).
- **Testes reforçados**: fake LLM ecoa o slug do tipo (AC-004 agora verifica
  `len==1`); adicionados testes p/ 422 (slug inválido/cross-empresa), `[]`=nenhuma,
  ordem da seleção e revisão `disabled` ignorada.

## Verificação

- `pytest tests/` → 100 testes passando (10 na F-005 + atualização de S003/S005).
- `ruff check app tests` → limpo.
- `specs proof --strict F-005-revis-es-por-projeto-escopo-empresa` → todos os ACs PASS.

Próximas features: consumir as revisões selecionadas como etapas independentes, se desejado.