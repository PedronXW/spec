# F-048 — OIDC SSO por organização

## Histórias de usuário
- <U-001> **Como** empresa, **quero** login SSO via OIDC, **para** usar meu IdP corporativo.
- <U-002> **Como** segurança, **quero** validar id_token e estado, **para** evitar login forjado.

## Critérios de aceite
- AC-001 — [U-001] `authorization_url` contém client_id, redirect_uri, scope, state e endpoint.
- AC-002 — [U-001] `exchange_code` troca code por tokens no token_endpoint e exige id_token.
- AC-003 — [U-002] `verify_id_token` valida assinatura/aud/iss/exp e extrai sub/email/email_verified; inválido gera `OidcError`.

## Suposições
- A-001 — Configuração por organização (issuer/client_id/secret/endpoints). — confirmada
- A-002 — JWKS em produção; testes usam HS256 com chave injetada. — confirmada
- A-003 — Persistência/API de conexão ficam em spec posterior. — confirmada
