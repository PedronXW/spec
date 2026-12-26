# F-026 — Oráculo (ExpectationPack)

## O que foi feito

O Oráculo traduz estado/spec em `ExpectationPack` com ACs, políticas, DoD,
contratos e riscos.

Arquivos:
- `app/roles/oracle.py` — `expectation_from_state` e `OracleError`.
- `app/pipeline/nodes/knowledge.py` — capabilities no knowledge.
- `tests/roles/test_oracle.py`.

## Critérios de aceite

- **AC-001** — Pack com demand_id/summary/ACs. Provado por `test_pack_from_state`.
- **AC-002** — Policies com capabilities/idioma/gate/merge manual. Provado por `test_policies`.
- **AC-003** — DoD/contratos/riscos e erro sem AC. Provado por `test_derived_and_error`.

## Validação

```bash
python -m pytest tests/roles/test_oracle.py -q
python -m pytest -q
ruff check app tests/roles
```
