# F-035 — Assembleia laço de correção

## Histórias de usuário
- <U-001> **Como** plataforma, **quero** corrigir e reassemblar até 2 vezes, **para** dar chance de convergência.
- <U-002> **Como** humano, **quero** receber pendências quando não converge, **para** decidir.

## Critérios de aceite
- AC-001 — [U-001] Aprovação inicial não dispara correções (0 ciclos, histórico 1).
- AC-002 — [U-001] Reprovação → correção → aprovação em até 2 ciclos.
- AC-003 — [U-002] Após 2 correções sem aprovação, status `needs_human_decision` preservando unresolved; histórico 3.

## Suposições
- A-001 — `correct_fn` recebe CorrectionList e devolve novos votos. — confirmada
- A-002 — Máximo 2 correções (3 assembleias). — confirmada
- A-003 — Sem LLM nesta spec; callbacks fake nos testes. — confirmada
