# F-039 — Arquiteto: gerador de testes

## O que foi feito

Gerador determinístico de testes estruturais (arquivo não-vazio e seções).

Arquivos:
- `app/architect/tools/tests.py` — `generate_file_test`, `generate_sections_test`, `ToolError`.
- `tests/architect/test_test_generator.py`.

## Critérios de aceite

- **AC-001** — Teste read-only de arquivo não-vazio, determinístico. Provado por `test_generate_file_test`.
- **AC-002** — Teste de seções case-insensitive com ac_id. Provado por `test_generate_sections_test`.
- **AC-003** — Entradas vazias geram erro. Provado por `test_invalid_inputs`.

## Validação

```bash
python -m pytest tests/architect/test_test_generator.py -q
python -m pytest -q
ruff check app tests/architect
```
