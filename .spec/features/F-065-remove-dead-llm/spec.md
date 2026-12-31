# F-065 — Remoção da stack LLM morta

## Contexto

`services/gateway.py` e `delivery_agents/smith_llm.py` só eram usados por testes.
O fluxo real de delivery chamava o Smith determinístico.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** remover a stack LLM não usada, **para**
  não manter dois caminhos de revisão.
- <U-002> **Como** time, **quero** o delivery usando o Smith determinístico, **para**
  manter o comportamento atual.

## Critérios de aceite

- AC-001 — [U-001] `services/gateway.py` e `delivery_agents/smith_llm.py` são
  removidos, junto de seus testes.
- AC-002 — [U-002] `run_delivery` usa `smith_review` diretamente e preserva o
  contrato de `DeliveryResult`.
- AC-003 — [U-001] Settings `llm_model_analyze/implement/test/review` são
  removidos.
- AC-004 — [U-002] Suíte de delivery/roles continua verde.
- AC-005 — [U-001] `docs/features/F-065-remove-dead-llm.md` cita os ACs.

## Suposições

- A-001 — A unificação de tenancy (`Company` → `Organization`) fica para uma
  spec própria por envolver migração de dados. — confirmada
- A-002 — Contratos de API não mudam. — confirmada
