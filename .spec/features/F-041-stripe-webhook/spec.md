# F-041 — Stripe webhook billing

## Histórias de usuário
- <U-001> **Como** Stripe, **quero** webhooks assinados, **para** ativar planos/créditos com segurança.
- <U-002> **Como** plataforma, **quero** mapear eventos em ações de billing, **para** desacoplar Stripe da persistência.

## Critérios de aceite
- AC-001 — [U-001] Verificação de assinatura Stripe válida/inválida/expirada (tolerance).
- AC-002 — [U-002] `checkout.session.completed` → ação `activate_plan` com company/plan/credits.
- AC-003 — [U-002] `invoice.paid` → `add_credits`; `subscription.updated` → `update_plan`; outros ignorados.
- AC-004 — [U-001] Metadata sem company_id ou valores inválidos geram `StripeError`.

## Suposições
- A-001 — Assinatura `t=...,v1=...` HMAC SHA-256 do corpo. — confirmada
- A-002 — Ação é aplicada por outro serviço (billing core). — confirmada
- A-003 — Credenciais reais entram depois; testes locais. — confirmada
