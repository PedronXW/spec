# F-045 — Stripe checkout e portal

## Histórias de usuário
- <U-001> **Como** cliente, **quero** iniciar checkout e abrir o portal, **para** assinar/gerenciar o plano.
- <U-002> **Como** segurança, **quero** falhar sem chave, **para** não chamar Stripe sem credencial.

## Critérios de aceite
- AC-001 — [U-001] `create_checkout_session` posta com auth, price, metadata(company/plan), URLs.
- AC-002 — [U-001] `create_portal_session` posta customer/return_url com auth.
- AC-003 — [U-002] Sem `stripe_secret_key` gera `StripeError`.

## Suposições
- A-001 — API Stripe REST via httpx; testes com MockTransport. — confirmada
- A-002 — Checkout `mode=subscription`. — confirmada
- A-003 — Credenciais reais depois (F-058). — confirmada
