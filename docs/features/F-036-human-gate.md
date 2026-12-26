# F-036 — Decisão humana da assembleia

## O que foi feito

Decisões explícitas do humano sobre o veredito: aprovar, rejeitar ou autorizar
ciclos extras, sem merge automático.

Arquivos:
- `app/roles/human_gate.py` — `apply_human_decision`, `HumanDecisionResult`.
- `tests/roles/test_human_gate.py`.

## Critérios de aceite

- **AC-001** — `approve` → `approved_for_dev_review`. Provado por `test_approve`.
- **AC-002** — `reject` → `changes_required`. Provado por `test_reject`.
- **AC-003** — `extra_cycles` marca flag. Provado por `test_extra_cycles`.
- **AC-004** — Decisão inválida gera erro. Provado por `test_invalid`.

## Validação

```bash
python -m pytest tests/roles/test_human_gate.py -q
python -m pytest -q
ruff check app tests/roles
```
