# F-040 — Billing: entitlements e créditos

## Histórias de usuário
- <U-001> **Como** cliente, **quero** planos com entitlements e créditos, **para** controlar uso e capacidades.
- <U-002> **Como** plataforma, **quero** medir consumo e bloquear sem saldo, **para** evitar uso não pago.

## Critérios de aceite
- AC-001 — [U-001] Planos free/starter/pro com entitlements; plano desconhecido gera erro.
- AC-002 — [U-002] Carteira de créditos: adicionar e cobrar gera UsageRecord e atualiza saldo.
- AC-003 — [U-002] Saldo insuficiente bloqueia a cobrança (`InsufficientCredits`) e preserva saldo.
- AC-004 — [U-002] Histórico de uso é listado por organização.

## Suposições
- A-001 — Créditos são inteiros; custo calculado fora (tokens→créditos). — confirmada
- A-002 — Planos em código nesta spec (sem Stripe). — confirmada
- A-003 — Carteira criada sob demanda com saldo 0. — confirmada
