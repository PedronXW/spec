# F-054 — Remoção de código morto e limpeza

## Contexto

Vários módulos existem apenas para testes ou não estão conectados ao app:
billing, architect, eval, OIDC/WorkOS, GitHub App, Slack/Kanban, assembleia,
human gate e um enum de review duplicado. Este código aumenta a superfície sem
entregar valor no fluxo atual.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** remover o que não é usado, **para**
  reduzir código morto, dependências e confusão.
- <U-002> **Como** mantenedor, **quero** que o app continue funcionando, **para**
  não quebrar API, testes e fluxo de entrega.

## Critérios de aceite

- AC-001 — [U-001] Módulos mortos deixam de existir/importar: `app.billing`,
  `app.architect`, `app.eval`, `app.auth.oidc`, `app.auth.workos`,
  `app.integrations.github_app`, `app.integrations.slack`,
  `app.integrations.kanban`, `app.roles.assembly`, `app.roles.assembly_loop`,
  `app.roles.human_gate`, `app.domain.review`.
- AC-002 — [U-001] Modelos `CreditWallet`/`UsageRecord` e settings
  `stripe_secret_key`, `workos_*`, `github_app_*` e `github_webhook_secret`
  deixam de existir.
- AC-003 — [U-002] O app continua importando, criando rotas e passando a suíte
  completa existente.
- AC-004 — [U-001] Testes e docs das features removidas são eliminados ou
  atualizados; README/self-host não anunciam mais billing, OIDC/WorkOS, GitHub
  App, Slack ou Kanban.
- AC-005 — [U-002] `docs/features/F-054-dead-code-cleanup.md` cita cada AC.

## Suposições

- A-001 — Os módulos removidos não têm roadmap ativo e podem voltar via nova
  spec quando forem conectados. — confirmada
- A-002 — Contratos públicos da API não mudam. — confirmada
