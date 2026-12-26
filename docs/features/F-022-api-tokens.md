# F-022 — API tokens org/projeto/usuário

## O que foi feito

Implementamos tokens de API com hash, escopos, expiração/revogação e principal
para automações (CLI/CI), além da autenticação por token de usuário.

Arquivos:
- `app/db/models.py` — `ApiToken` (hash, prefixo, escopos, expiração/revogação).
- `app/tokens/service.py` — criação/verificação/revogação e `ensure_scope`.
- `app/api/deps.py` — `ApiTokenPrincipal`/`ApiTokenPrincipalDep` e token de usuário no `CurrentUser`.
- `app/api/routes/tokens.py` — criar/listar/revogar e `/tokens/whoami`.
- `app/api/schemas/__init__.py` — schemas de tokens.
- `scripts/constitution/checks.py` — C-AUTH/C-TENANT aceitam `ApiTokenPrincipalDep`.
- `tests/tokens/test_api_tokens.py`.

## Critérios de aceite

- **AC-001** — Token org/projeto/usuário retorna segredo uma vez; banco guarda hash+prefixo.
  Provado por `test_create_and_hash`.
- **AC-002** — Verificação atualiza `last_used`; revogado/expirado/inválido é rejeitado.
  Provado por `test_verify_and_revoke`.
- **AC-003** — Autorização por papel (org/projeto/usuário) e helper de escopo.
  Provado por `test_authorization_and_scope`.
- **AC-004** — Token de usuário autentica `/users/me`; org/projeto validam em `/tokens/whoami`;
  listar/revogar funcionam. Provado por `test_usage`.

## Validação

```bash
python -m pytest tests/tokens/test_api_tokens.py -q
python -m pytest -q   # suíte completa verde
ruff check app tests/tokens
```

## Limitações / próximos passos

A integração de escopos nas rotas de execução/CLI entra na F-032. Rotação
automática e quotas por token ficam para as fases de billing/enterprise.
