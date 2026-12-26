# F-040 — Billing: entitlements e créditos

## O que foi feito

Planos com entitlements, carteira de créditos e medição de uso com bloqueio por
saldo insuficiente.

Arquivos:
- `app/billing/plans.py` — planos free/starter/pro.
- `app/billing/service.py` — carteira, add/charge e histórico.
- `app/db/models.py` — `CreditWallet`, `UsageRecord`.
- `tests/billing/test_billing.py`.

## Critérios de aceite

- **AC-001** — Planos/entitlements; desconhecido erro. Provado por `test_plans`.
- **AC-002** — Adicionar/cobrar gera uso e saldo. Provado por `test_wallet_and_charge`.
- **AC-003** — Saldo insuficiente bloqueia. Provado por `test_insufficient_credits`.
- **AC-004** — Histórico por organização. Provado por `test_usage_history`.

## Validação

```bash
python -m pytest tests/billing/test_billing.py -q
python -m pytest -q
ruff check app tests/billing
```
