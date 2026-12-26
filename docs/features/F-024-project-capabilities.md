# F-024 — Capability flags por projeto

## O que foi feito

Adicionamos `capabilities` por projeto com defaults, validação e helper de
verificação, persistidos no `ProjectConfig`.

Arquivos:
- `app/domain/capabilities.py` — defaults, validação e `capability_enabled`.
- `app/db/models.py` — `ProjectConfig.capabilities`.
- `app/db/session.py` — migração da coluna.
- `app/api/schemas/__init__.py` — capabilities em out/update.
- `app/services/project.py` + rota — merge de defaults e validação.
- `tests/test_project_capabilities.py`.

## Critérios de aceite

- **AC-001** — Defaults expostos por projeto. Provado por `test_defaults`.
- **AC-002** — Update persiste e rejeita chave/tipo inválidos. Provado por `test_update_and_validation`.
- **AC-003** — `capability_enabled` aplica override/default e é usado na saída. Provado por `test_helper`.

## Validação

```bash
python -m pytest tests/test_project_capabilities.py -q
python -m pytest -q
ruff check app tests
```

## Limitações / próximos passos

As capacidades passam a ser consumidas pelos módulos do pipeline e billing nas
fases P1/P4.
