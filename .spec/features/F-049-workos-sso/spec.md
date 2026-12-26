# F-049 — SAML SSO via WorkOS

## Histórias de usuário
- <U-001> **Como** empresa, **quero** SSO SAML via WorkOS, **para** usar meu IdP corporativo sem implementar SAML.
- <U-002> **Como** segurança, **quero** config obrigatória e troca de code, **para** autenticar com segurança.

## Critérios de aceite
- AC-001 — [U-001] `authorization_url` monta URL com client_id/redirect_uri/state.
- AC-002 — [U-001] `get_profile` troca code no WorkOS e retorna perfil (id/email/email_verified).
- AC-003 — [U-002] Configuração ausente ou resposta inválida geram `WorkOsError`.

## Suposições
- A-001 — WorkOS REST via httpx; testes com mock. — confirmada
- A-002 — Profile vem da resposta do token. — confirmada
- A-003 — Credenciais reais entram depois (F-058). — confirmada
