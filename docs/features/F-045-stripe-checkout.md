# F-045 — Stripe checkout e portal

## O que foi feito

Cliente Stripe para criar checkout session e portal session via REST, com auth e
metadados de empresa/plano.

Arquivos:
- `app/billing/checkout.py` — `StripeCheckoutClient`.
- `app/config/settings.py` — `stripe_secret_key`.
- `tests/billing/test_checkout.py`.

## Critérios de aceite

- **AC-001** — Checkout body/auth/metadata. Provado por `test_checkout_session`.
- **AC-002** — Portal body/auth. Provado por `test_portal_session`.
- **AC-003** — Sem chave gera erro. Provado por `test_missing_key`.

## Validação

```bash
python -m pytest tests/billing/test_checkout.py -q
python -m pytest -q
ruff check app tests/billing
```
