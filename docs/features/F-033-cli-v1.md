# F-033 — CLI v1

## O que foi feito

CLI HTTP para `whoami`, `events` e `evidence`, com token/base por env ou flags,
saída JSON e exit codes.

Arquivos:
- `app/cli/__init__.py` — comandos e `main`.
- `app/cli/__main__.py` — execução via `python -m app.cli`.
- `tests/test_cli.py`.

## Critérios de aceite

- **AC-001** — Endpoints corretos com Bearer token. Provado por `test_whoami_events_evidence`.
- **AC-002** — Exit codes 0/1/2 e JSON. Provado por `test_main_exit_codes`.
- **AC-003** — Token/base por env ou flags. Provado por `test_token_and_base_resolution`.

## Validação

```bash
python -m pytest tests/test_cli.py -q
python -m pytest -q
ruff check app tests
```
