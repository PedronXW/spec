# F-027 — Morpheus (PlanDAG)

## O que foi feito

Morpheus converte `ExpectationPack` em `PlanDAG`, escolhendo ferramenta por
`test_kind`, mapeando dependências e params.

Arquivos:
- `app/roles/morpheus.py` — `plan_from_expectation` e `MorpheusError`.
- `tests/roles/test_morpheus.py`.

## Critérios de aceite

- **AC-001** — Um PlanNode por AC com tool por test_kind e params. Provado por `test_nodes_and_tools`.
- **AC-002** — Dependências mapeadas para `T-<ac>`; acceptance_checks. Provado por `test_dependencies`.
- **AC-003** — Sem AC gera erro; ids únicos; fallback implement. Provado por `test_errors_and_fallback`.

## Validação

```bash
python -m pytest tests/roles/test_morpheus.py -q
python -m pytest -q
ruff check app tests/roles
```
