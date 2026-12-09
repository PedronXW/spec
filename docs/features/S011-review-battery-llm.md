# S011 — Review battery (LLM)

Feature que adiciona o nó `review_battery` à esteira: após `pr`, executa os
ReviewTypes ativos (S010) via LLM sobre o contexto da mudança, consolida um
veredito (approved/changes_required) e persiste `review_results` na demanda.

## Critérios de aceite implementados

- **AC-001** — Nó `review_battery` carrega os ReviewTypes ativos, executa cada um via LLM (structured output `ReviewResult {slug, verdict, findings}`) e persiste `review_results`. _(dono: T-BATTERY)_
- **AC-002** — Consolidação: finding de severidade bloqueante (∈ `blocking_severities` do tipo) → `changes_required`; senão `approved`. _(dono: T-BATTERY)_
- **AC-003** — Demanda avança para `reviewed` (approved) ou `review_failed` (changes_required); `status_history` registra. _(dono: T-BATTERY)_
- **AC-004** — `GET /demands/{id}` expõe `review_results` e `review_verdict`. _(dono: T-API)_

## Notas técnicas

- **`app/pipeline/state.py`**: `ReviewFinding` (severity, file, issue, suggestion)
  e `ReviewResult` (slug, verdict, findings).
- **`app/pipeline/nodes/review_battery.py`**: `_active_review_types()` (enabled),
  `_build_context` (implementation + tests + ACs), executa LLM por tipo
  (fallback: approved sem findings em erro), consolida por `blocking_severities`.
- **Grafo**: `pr → review_battery → END`.
- **`DemandStatus.review_failed`** adicionado (não-terminal).
- **Modelo `Demand`**: colunas `review_results` (JSON) e `review_verdict` (String).
- **Compatibilidade**: pipeline agora termina em `reviewed`/`review_failed`; testes
  de S005/S009 atualizados para `pr_ready`/`verified` como transições.

## Ajustes do deep review (F4)

- **Guard no `review_battery` (high)**: só roda se `status == pr_ready` (evita
  sobrescrever `pr_failed` com `reviewed`).
- **Fail-closed (high)**: erro ao executar uma revisão → `changes_required` com
  finding `high` (antes `except Exception` aprovava silenciosamente).
- **Consolidação por tipo (medium)**: finding bloqueia apenas se a severidade
  estiver no `blocking_severities` do próprio ReviewType (antes union global).
- **`_active_review_types`** retorna dicts (não ORM detached).

## Verificação

- `pytest tests/` → 76 testes passando (5 novos + 71 de S001–S010).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S011-review-battery-llm` → todos os ACs PASS.

Próximas features: S012 (preview environment), S013 (review workflow + UI).