# F-044 — Assist mode e tool factory

## O que foi feito

Assist mode (revisão Smith + sugestão de ferramentas) e fábrica de manifestos a
partir de templates docs/tests.

Arquivos:
- `app/architect/assist.py` — `assist`, `suggest_tools`, `AssistError`.
- `app/architect/factory.py` — `build_manifest`, `FactoryError`.
- `tests/architect/test_assist_factory.py`.

## Critérios de aceite

- **AC-001** — Sugestão por extensão. Provado por `test_suggest_tools`.
- **AC-002** — Assist com veredito + ferramentas; vazio erro. Provado por `test_assist`.
- **AC-003** — Manifestos docs/tests; kind inválido erro. Provado por `test_factory`.

## Validação

```bash
python -m pytest tests/architect/test_assist_factory.py -q
python -m pytest -q
ruff check app tests/architect
```
