# F-013 — Gates de review e merge

## Histórias de usuário
- <U-001> **Como** mantenedor, **quero** reviews mínimas obrigatórias para código, **para** não mergear sem security/correctness/tests/quality.
- <U-002> **Como** mantenedor, **quero** bloquear o approve se os testes não estiverem verdes, **para** não mergear com regressão.

## Critérios de aceite
- AC-001 — [U-001] demanda `kind=code` com `review_slugs=[]` ganha as reviews base exigidas (security/correctness/tests/quality) habilitadas.
- AC-002 — [U-001] `docs/infra` com `review_slugs=[]` permanecem sem reviews.
- AC-003 — [U-001] seleção explícita não vazia é preservada (sem forçar extras).
- AC-004 — [U-002] `approve_review` falha (409) se `test_results` vazio ou com status != ok.
- AC-005 — [U-002] `approve_review` passa com todos os `test_results` ok.

## Suposições
- A-001 — Reviews base são os slugs do seed (`security/correctness/tests/quality`), se habilitadas. — confirmada
- A-002 — Seleção explícita é opt-out consciente. — confirmada
- A-003 — O gate de testes usa `test_results` persistido pelo verify. — confirmada

## Perguntas em aberto
- Nenhuma.
