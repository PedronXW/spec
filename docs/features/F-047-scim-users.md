# F-047 — SCIM Users provisioning

## O que foi feito

Endpoints SCIM 2.0 para provisionar/listar/desativar usuários por organização,
usando token org com escopo `scim:users` (ou admin), criando memberships.

Arquivos:
- `app/scim/service.py` — create/list/deactivate/to_scim.
- `app/api/routes/scim.py` — `/scim/v2/Users`.
- `app/tokens/service.py` — escopo `scim:users`.
- `tests/scim/test_scim.py`.

## Critérios de aceite

- **AC-001** — Create cria usuário + memberships. Provado por `test_create_and_list`.
- **AC-002** — List por org. Provado por `test_create_and_list`.
- **AC-003** — Deactivate remove memberships; token negado. Provado por `test_deactivate_and_denied_tokens`.
- **AC-004** — Payload inválido 400. Provado por `test_invalid_payload`.

## Validação

```bash
python -m pytest tests/scim -q
python -m pytest -q
ruff check app tests/scim
```
