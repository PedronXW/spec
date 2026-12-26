# F-021 — AuthProvider local e Supabase

## O que foi feito

Adicionamos seleção de provedor de identidade (`local` default) e suporte a
tokens Supabase (HS256/JWKS), com vínculo de identidade por e-mail verificado.

Arquivos:
- `app/auth/supabase.py` — verificação de token e vínculo `identities`.
- `app/db/models.py` — `Identity` (provider/subject único por usuário).
- `app/config/settings.py` — `auth_provider`, `supabase_*`.
- `app/api/deps.py` — autenticação por provider e resolução de org/workspace.
- `app/api/routes/auth.py` — endpoints de senha retornam 409 no modo Supabase.
- `tests/auth/test_auth_provider.py`.

## Critérios de aceite

- **AC-001** — `auth_provider` default `local`; Supabase sem segredo/JWKS falha com erro claro.
  Provado por `test_settings_provider_and_config`.
- **AC-002** — Verificação HS256/JWKS extrai subject/email/email_verified e rejeita inválido/expirado.
  Provado por `test_verify_token`.
- **AC-003** — Vínculo idempotente por e-mail verificado; não verificado/desconhecido rejeitado.
  Provado por `test_link_identity`.
- **AC-004** — `/users/me` com token Supabase resolve usuário/org; inválido → 401; local inalterado;
  senha → 409 no modo Supabase. Provado por `test_api_supabase_token`.

## Validação

```bash
python -m pytest tests/auth/test_auth_provider.py -q
python -m pytest -q   # suíte completa verde
ruff check app tests/auth
```

## Limitações / próximos passos

Credenciais Supabase reais entram no fim (F-058). MFA e SCIM ficam para as fases
enterprise. Tokens de API (org/projeto/usuário) entram na F-022.
