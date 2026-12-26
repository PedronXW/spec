# F-049 — SAML SSO via WorkOS

## O que foi feito

Cliente WorkOS para SAML: authorization URL, troca de code e perfil.

Arquivos:
- `app/auth/workos.py` — `WorkOsClient`, `WorkOsProfile`, `WorkOsError`.
- `app/config/settings.py` — workos client/secret/redirect.
- `tests/auth/test_workos.py`.

## Critérios de aceite

- **AC-001** — Authorization URL. Provado por `test_authorization_url`.
- **AC-002** — Troca de code e perfil. Provado por `test_get_profile`.
- **AC-003** — Config/resposta inválida erro. Provado por `test_errors`.

## Validação

```bash
python -m pytest tests/auth/test_workos.py -q
python -m pytest -q
ruff check app tests/auth
```
