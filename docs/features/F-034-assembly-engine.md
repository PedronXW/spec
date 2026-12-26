# F-034 — Assembleia engine

## O que foi feito

Agregação de votos com quórum (≥3), maioria, bloqueio por severidade grave e
derivação de CorrectionList.

Arquivos:
- `app/roles/assembly.py` — `assemble`.
- `tests/roles/test_assembly.py`.

## Critérios de aceite

- **AC-001** — Quórum+maioria sem grave → `approved_for_dev_review`. Provado por `test_quorum_majority_approves`.
- **AC-002** — Grave bloqueia e gera CorrectionList. Provado por `test_grave_blocks_and_correction_list`.
- **AC-003** — Sem quórum/empate → `needs_human_decision`. Provado por `test_no_quorum_or_tie_needs_human`.
- **AC-004** — CorrectionList com owner/target/severity. Provado por `test_correction_list_derivation`.

## Validação

```bash
python -m pytest tests/roles/test_assembly.py -q
python -m pytest -q
ruff check app tests/roles
```
