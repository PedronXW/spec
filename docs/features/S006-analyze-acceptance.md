# S006 — Análise e critérios de aceite

Feature que adiciona o nó `analyze` à esteira: após `knowledge`, define o plano
(o que fazer) e os critérios de aceite (ACs) da demanda via LLM estruturado
(Pydantic), com fallback determinístico, e persiste tudo na demanda.

## Critérios de aceite implementados

- **AC-001** — Nó `analyze` (após `knowledge`) gera `plan` + `acceptance_criteria` via LLM estruturado (Pydantic), com fallback determinístico. _(dono: T-ANALYZE)_
- **AC-002** — ACs persistidos na demanda (`acceptance_criteria` JSON) com `id` único e `description`. _(dono: T-PERSIST)_
- **AC-003** — Demanda avança para `analyzed`; `status_history` registra a transição. _(dono: T-PERSIST)_
- **AC-004** — `GET /demands/{id}` expõe `plan` e `acceptance_criteria`. _(dono: T-API)_

## Notas técnicas

- **`app/pipeline/state.py`**: schemas `AcceptanceCriterion` (`id`, `description`)
  e `Analysis` (`plan`, `acceptance_criteria`); `PipelineState` ganha
  `plan` e `acceptance_criteria`.
- **`app/pipeline/nodes/analyze.py`**: usa `knowledge` como contexto, LLM
  estruturado; fallback gera AC genérico a partir do título.
- **Grafo**: `classify → knowledge → analyze → END`.
- **`app/services/pipeline.py`**: estado inicial inclui `plan`/ACs existentes;
  resultado retorna os novos.
- **Modelo `Demand`**: colunas `plan` (Text) e `acceptance_criteria` (JSON).
- **Nota de compatibilidade**: o pipeline agora termina em `analyzed` (antes
  `knowledge_ready`); testes da S004/S005 atualizados para refletir o estado final.

## Verificação

- `pytest tests/` → 49 testes passando (5 novos + 44 de S001–S005).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S006-analyze-acceptance` → todos os ACs PASS.

Próximas features: S007 (implementer/sandbox), S008 (verifier).