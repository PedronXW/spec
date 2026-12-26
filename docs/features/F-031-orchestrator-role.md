# F-031 — Orquestrador v1

## O que foi feito

Composição Oracle → Morpheus → Smith (determinístico + LLM opcional) → Neo,
bloqueando aplicação quando a revisão reprova.

Arquivos:
- `app/roles/orchestrator.py` — `run_delivery`, `DeliveryResult`, `OrchestratorError`.
- `tests/roles/test_orchestrator.py`.

## Critérios de aceite

- **AC-001** — Compõe papéis e aplica artefatos aprovados. Provado por `test_run_delivery_applies`.
- **AC-002** — `changes_required` bloqueia escrita. Provado por `test_blocked_does_not_apply`.
- **AC-003** — Sem implementação gera erro; plano cobre ACs. Provado por `test_missing_implementation`.

## Validação

```bash
python -m pytest tests/roles/test_orchestrator.py -q
python -m pytest -q
ruff check app tests/roles
```
