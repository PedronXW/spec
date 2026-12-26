# F-030 — Neo executor de artefatos

## O que foi feito

Neo aplica artefatos em uma raiz segura, rejeitando path traversal/absolutos e
conflitos de conteúdo.

Arquivos:
- `app/roles/neo.py` — `apply_artifacts`, `NeoError`.
- `tests/roles/test_neo.py`.

## Critérios de aceite

- **AC-001** — Aplica arquivos e retorna caminhos. Provado por `test_apply_artifacts`.
- **AC-002** — Rejeita absoluto/traversal. Provado por `test_rejects_traversal`.
- **AC-003** — Duplicado divergente falha; idêntico ok. Provado por `test_duplicate_conflict`.

## Validação

```bash
python -m pytest tests/roles/test_neo.py -q
python -m pytest -q
ruff check app tests/roles
```
