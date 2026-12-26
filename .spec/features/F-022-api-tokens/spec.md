# F-022 — API tokens org/projeto/usuario

## Histórias de usuário
- <U-001> **Como** administrador, **quero** criar tokens por organização, projeto ou usuário, **para** automações (CI/CLI) com escopo mínimo.
- <U-002> **Como** segurança, **quero** armazenar apenas hash e permitir revogação/expiração, **para** reduzir risco de vazamento.
- <U-003> **Como** consumidor, **quero** validar o token e obter o principal (tenant/escopos), **para** executar ações autorizadas.

## Critérios de aceite
- AC-001 — [U-001] Criar token org/projeto/usuário retorna o segredo **uma vez**; o banco guarda apenas `sha256` + prefixo (nunca o texto plano).
- AC-002 — [U-002] Verificar token válido retorna principal (owner_type/org/workspace/scopes) e atualiza `last_used`; revogado/expirado/inválido é rejeitado.
- AC-003 — [U-001] Autorização de criação: org exige owner/admin; projeto exige admin do projeto ou da org; usuário só cria para si; helper de escopo nega escopo ausente.
- AC-004 — [U-003] Token de usuário autentica `/users/me`; tokens org/projeto validam em `/tokens/whoami`; listar/revogar funcionam.

## Suposições
- A-001 — Formato `dp_<owner_type>_<segredo>`; hash SHA-256; prefixo armazenado para exibição. — confirmada
- A-002 — `owner_type` é `user|org|project`; `owner_id` string; `company_id` tenant; `workspace_id` opcional. — confirmada
- A-003 — Escopos allowlist: `runs:write`, `reviews:write`, `events:write`, `events:read`, `audit:read`, `admin`. — confirmada
- A-004 — Tokens não contornam autorização de rota; principal carrega escopos para o CLI/API (F-032). — confirmada
- A-005 — Expiração opcional em dias; `revoked_at` desabilita o token. — confirmada
- A-006 — Gestão em `/tokens`; texto plano só na resposta de criação. — confirmada

## Perguntas em aberto
- Nenhuma.
