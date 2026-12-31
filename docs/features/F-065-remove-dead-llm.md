# F-065 — Remoção da stack LLM morta

## O que foi feito

### AC-001 — Removidos
`services/gateway.py`, `delivery_agents/smith_llm.py` e seus testes.

### AC-002 — Delivery determinístico
`run_delivery` usa `smith_review` diretamente e mantém `DeliveryResult`.

### AC-003 — Settings
Removidos `llm_model_analyze`, `llm_model_implement`, `llm_model_test` e
`llm_model_review`.

### AC-004 — Suíte
Testes de roles, delivery e pipeline continuam verdes.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Pendência consciente
A unificação `Company` → `Organization` não foi feita nesta spec por envolver
migração de dados e compatibilidade de API.

## Validação

```bash
python -m pytest tests/test_remove_dead_llm.py tests/roles tests/test_delivery_api.py -q
python -m pytest -q
```
