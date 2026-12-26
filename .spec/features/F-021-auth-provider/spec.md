# F-021 — AuthProvider local e Supabase

## Histórias de usuário
- <U-001> **Como** operador, **quero** escolher o provedor de identidade (local ou Supabase), **para** usar credenciais gerenciadas sem reescrever a API.
- <U-002> **Como** usuário Supabase, **quero** que meu token seja validado e vinculado ao meu usuário, **para** acessar a plataforma com o login gerenciado.
- <U-003> **Como** segurança, **quero** rejeitar tokens inválidos/expirados e não vincular e-mails não verificados, **para** evitar sequestro de conta.

## Critérios de aceite
- AC-001 — [U-001] `auth_provider` default `local`; modo `supabase` exige segredo HS256 ou JWKS e falha com erro claro se não configurado.
- AC-002 — [U-002] Verificação de token Supabase (HS256/JWKS) extrai subject/email/email_verified e rejeita assinatura inválida/expirado.
- AC-003 — [U-002] Vínculo de identidade por e-mail verificado cria `identities(provider=supabase, subject)` idempotente; e-mail não verificado/desconhecido é rejeitado.
- AC-004 — [U-003] `/users/me` com token Supabase resolve usuário e org/workspace ativos; token inválido/expirado → 401; modo local inalterado; endpoints de senha retornam 409 no modo Supabase.

## Suposições
- A-001 — Default `auth_provider=local`; credenciais Supabase entram depois. — confirmada
- A-002 — Verificação Supabase suporta HS256 (segredo) e JWKS (RS256); testes usam HS256. — confirmada
- A-003 — Vínculo só com e-mail verificado; sem auto-provisionamento de usuário/org. — confirmada
- A-004 — Org/workspace vêm das memberships; tokens Supabase não carregam claims de tenant. — confirmada
- A-005 — Endpoints de senha (register/login/refresh/change-password) retornam 409 no modo Supabase. — confirmada
- A-006 — MFA fica para fase posterior. — confirmada

## Perguntas em aberto
- Nenhuma.
