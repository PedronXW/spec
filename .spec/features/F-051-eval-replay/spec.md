# F-051 — Eval e replay harness

## Histórias de usuário
- <U-001> **Como** mantenedor, **quero** rodar casos de avaliação, **para** medir regressões do Smith.
- <U-002> **Como** operador, **quero** um resumo de aprovação, **para** acompanhar qualidade.

## Critérios de aceite
- AC-001 — [U-001] `run_cases` avalia artefatos via Smith e marca passed conforme esperado.
- AC-002 — [U-002] `summary` retorna total/passed/rate (0.0 sem casos).
- AC-003 — [U-001] Caso com expectativa divergente é marcado failed.

## Suposições
- A-001 — Sem LLM; usa Smith determinístico. — confirmada
- A-002 — Expectativas `approved|changes_required`. — confirmada
- A-003 — Sem persistência; harness em memória. — confirmada
