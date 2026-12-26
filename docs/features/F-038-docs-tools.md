# F-038 — Ferramentas de documentação

## O que foi feito

Gerador e validador determinísticos de documentação por seções.

Arquivos:
- `app/architect/tools/docs.py` — `generate_docs`, `validate_docs`, `DocsError`.
- `tests/architect/test_docs_tools.py`.

## Critérios de aceite

- **AC-001** — Geração determinística de Markdown. Provado por `test_generate_docs`.
- **AC-002** — Validação de seções faltantes. Provado por `test_validate_docs`.
- **AC-003** — Título vazio erro; conteúdo vazio faltantes. Provado por `test_errors_and_empty`.

## Validação

```bash
python -m pytest tests/architect/test_docs_tools.py -q
python -m pytest -q
ruff check app tests/architect
```
