# F-035 — Assembleia laço de correção

## O que foi feito

Laço de correção com até 2 ciclos (3 assembleias), terminando em aprovação ou
`needs_human_decision` com pendências preservadas.

Arquivos:
- `app/roles/assembly_loop.py` — `run_assembly_loop`, `LoopResult`.
- `tests/roles/test_assembly_loop.py`.

## Critérios de aceite

- **AC-001** — Aprovação inicial sem correções. Provado por `test_immediate_approval`.
- **AC-002** — Correção e aprovação em até 2 ciclos. Provado por `test_one_correction_then_approval`.
- **AC-003** — 2 correções sem aprovação → `needs_human_decision`. Provado por `test_two_corrections_then_human`.

## Validação

```bash
python -m pytest tests/roles/test_assembly_loop.py -q
python -m pytest -q
ruff check app tests/roles
```
