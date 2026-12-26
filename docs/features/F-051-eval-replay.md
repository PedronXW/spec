# F-051 — Eval e replay harness

## O que foi feito

Harness em memória para avaliar artefatos com Smith e medir taxa de aprovação.

Arquivos:
- `app/eval/runner.py` — `EvalCase`, `run_cases`, `summary`.
- `tests/eval/test_eval.py`.

## Critérios de aceite

- **AC-001** — Avalia e marca passed. Provado por `test_run_cases`.
- **AC-002** — Summary total/passed/rate. Provado por `test_summary`.
- **AC-003** — Divergência marca failed. Provado por `test_mismatch_failed`.

## Validação

```bash
python -m pytest tests/eval/test_eval.py -q
python -m pytest -q
ruff check app tests/eval
```
