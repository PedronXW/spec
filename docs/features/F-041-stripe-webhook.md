# F-041 — Stripe webhook billing

## O que foi feito

Verificação de assinatura Stripe e mapeamento de eventos para ações de billing
(ativar plano, adicionar créditos, atualizar plano).

Arquivos:
- `app/billing/stripe.py` — `verify_stripe_signature`, `parse_event`, `StripeAction`.
- `tests/billing/test_stripe.py`.

## Critérios de aceite

- **AC-001** — Assinatura válida/inválida/expirada. Provado por `test_signature`.
- **AC-002** — Checkout → activate_plan. Provado por `test_checkout`.
- **AC-003** — Invoice/subscription/ignorados. Provado por `test_invoice_and_subscription`.
- **AC-004** — Metadata inválida gera erro. Provado por `test_invalid_metadata`.

## Validação

```bash
python -m pytest tests/billing/test_stripe.py -q
python -m pytest -q
ruff check app tests/billing
```
