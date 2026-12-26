# F-037 — Arquiteto: tool registry

## O que foi feito

Registry em memória com validação de semver e nome único para `ToolManifest`.

Arquivos:
- `app/architect/registry.py` — `ToolRegistry`, `ToolRegistryError`.
- `tests/architect/test_registry.py`.

## Critérios de aceite

- **AC-001** — Registrar/listar/obter. Provado por `test_register_list_get`.
- **AC-002** — Duplicata gera erro. Provado por `test_duplicate`.
- **AC-003** — Versão inválida gera erro. Provado por `test_invalid_version`.

## Validação

```bash
python -m pytest tests/architect/test_registry.py -q
python -m pytest -q
ruff check app tests/architect
```
