# F-029 — Smith LLM review

## O que foi feito

Revisão semântica via model gateway, fail-closed e combinação com o
determinístico (dedupe + bloqueio por severidade).

Arquivos:
- `app/roles/smith_llm.py` — `llm_review`, `review_artifacts`.
- `tests/roles/test_smith_llm.py`.

## Critérios de aceite

- **AC-001** — Prompt com artefatos e gateway `ReviewVerdict` em review. Provado por `test_llm_review_calls_gateway`.
- **AC-002** — Falha do gateway → `changes_required`/`high`. Provado por `test_gateway_failure_is_fail_closed`.
- **AC-003** — Determinístico + LLM, dedupe e bloqueio. Provado por `test_combined_review_and_dedupe`.

## Validação

```bash
python -m pytest tests/roles/test_smith_llm.py -q
python -m pytest -q
ruff check app tests/roles
```
