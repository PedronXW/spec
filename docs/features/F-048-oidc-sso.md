# F-048 — OIDC SSO por organização

## O que foi feito

Fluxo OIDC: authorization URL, troca de code e validação de id_token (JWKS em
produção; HS256 injetado nos testes).

Arquivos:
- `app/auth/oidc.py` — `authorization_url`, `exchange_code`, `verify_id_token`.
- `tests/auth/test_oidc.py`.

## Critérios de aceite

- **AC-001** — Authorization URL com parâmetros. Provado por `test_authorization_url`.
- **AC-002** — Troca de code e id_token. Provado por `test_exchange_code`.
- **AC-003** — Validação e extração de identidade. Provado por `test_verify_id_token`.

## Validação

```bash
python -m pytest tests/auth/test_oidc.py -q
python -m pytest -q
ruff check app tests/auth
```
