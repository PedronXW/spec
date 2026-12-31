# F-054 — Remoção de código morto e limpeza

## O que foi feito

### AC-001 — Módulos mortos removidos
Removidos `app.billing`, `app.architect`, `app.eval`, `app.auth.oidc`,
`app.auth.workos`, `app.integrations.github_app`, `app.integrations.slack`,
`app.integrations.kanban`, `app.roles.assembly`, `app.roles.assembly_loop`,
`app.roles.human_gate` e `app.domain.review`. `app.roles.__init__` foi ajustado
para exportar apenas os papéis ativos.

### AC-002 — Modelos e settings mortos removidos
Removidos os modelos `CreditWallet`/`UsageRecord` e os settings
`stripe_secret_key`, `workos_*`, `github_app_*` e `github_webhook_secret`.

### AC-003 — App continua funcionando
`create_app()` continua expondo as rotas de auth, projetos, demandas, tokens e
eventos; a suíte completa segue verde.

### AC-004 — Testes/docs/README limpos
Testes e docs das features removidas foram apagados. README e self-host não
anunciam mais billing, OIDC/WorkOS, GitHub App, Slack ou Kanban.
`scripts/real_gate.py` passou a exigir apenas Supabase, provider LLM, JWT, DB e
CORS. Capabilities `assembly` e `architect_tools` também foram removidas.

### AC-005 — Documentação
Este documento cita todos os ACs implementados.

## Validação

```bash
python -m pytest tests/test_dead_code_cleanup.py tests/test_selfhost_gate.py -q
python -m pytest -q
```
