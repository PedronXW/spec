# F-013 — Gates de review e merge

## AC-001 — Reviews mínimas para código
- `_selected_review_types`: se `kind=code` e `review_slugs=[]`, usa as reviews base
  habilitadas: `security`, `correctness`, `tests`, `quality`.
- Slug desabilitado/ausente é ignorado.

## AC-002 — Docs/infra
- `kind=docs/infra` com `review_slugs=[]` continua sem reviews (comportamento explícito).

## AC-003 — Seleção explícita
- `review_slugs` não vazio é preservado; o operador pode optar por um conjunto custom.
- O mínimo automático só vale para a seleção vazia.

## AC-004 — Gate de testes verdes
- `approve_review` rejeita (`ReviewStateError` → 409) se `test_results` vazio ou
  com qualquer status != `ok`.
- Vale para merge manual e auto.

## AC-005 — Aprovação
- Com todos os `test_results` ok, o approve segue e o status vira `approved`.

## Testes
- `tests/test_review_gate.py`: reviews base para code, docs vazio, seleção explícita,
  approve com teste vermelho/verde.
- Testes antigos ajustados (preview manual precisa de `test_results` ok; config `[]`
  agora testado com `kind=docs`).

## Limitações
- `requires_product_design_review` ainda não é aplicado (não há ReviewType product/design
  no seed); fica como follow-up.
- Serviços reais/build/smoke e regressão v2 continuam pendentes.
