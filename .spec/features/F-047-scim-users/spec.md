# F-047 — SCIM Users provisioning

## Histórias de usuário
- <U-001> **Como** IdP corporativo, **quero** provisionar usuários via SCIM, **para** automatizar acesso.
- <U-002> **Como** segurança, **quero** token org com escopo SCIM, **para** impedir provisionamento por outros tokens.

## Critérios de aceite
- AC-001 — [U-001] `POST /scim/v2/Users` cria usuário + memberships org/workspace.
- AC-002 — [U-001] `GET /scim/v2/Users` lista usuários da org.
- AC-003 — [U-002] `DELETE /scim/v2/Users/{id}` desativa (remove memberships); token não-org/sem escopo é negado.
- AC-004 — [U-002] Payload inválido gera erro 400.

## Suposições
- A-001 — Token de org com escopo `scim:users` (ou admin). — confirmada
- A-002 — Usuário provisionado entra como member, sem senha de login útil. — confirmada
- A-003 — Desativação remove memberships (não apaga o registro). — confirmada
