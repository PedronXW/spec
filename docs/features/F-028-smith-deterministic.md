# F-028 — Smith determinístico

## O que foi feito

Smith faz checagens objetivas de artefatos (compilação, segredos, escopo,
operações destrutivas) e retorna `ReviewVerdict`.

Arquivos:
- `app/roles/smith.py` — `smith_review`.
- `tests/roles/test_smith.py`.

## Critérios de aceite

- **AC-001** — Erro de compilação → `critical`/`changes_required`. Provado por `test_compile_error`.
- **AC-002** — Segredo literal → finding bloqueante. Provado por `test_secret`.
- **AC-003** — Fora de `allowed_paths` e destrutivo → `high`. Provado por `test_scope_and_destructive`.
- **AC-004** — Limpo → `approved`, determinístico. Provado por `test_clean_and_deterministic`.

## Validação

```bash
python -m pytest tests/roles/test_smith.py -q
python -m pytest -q
ruff check app tests/roles
```
