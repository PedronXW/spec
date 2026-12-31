# F-060 — LLM único via repository/service

## O que foi feito

### AC-001 — Fachada única de LLM
`app/repositories/external/llm.py` encapsula o client; `app/services/llm.py`
expõe `LLMService` e `LLMUnavailableError` para os nodes.

### AC-002 — Observabilidade via service
`app/services/observability.py` expõe `get_tracer`, usado pelos nodes.

### AC-003 — Nodes sem SDK
Nodes não importam mais `app.integrations.llm` nem
`app.integrations.telemetry`; o baseline de arquitetura foi reduzido.

### AC-004 — Suíte verde
Testes de LLM, classify/knowledge, review, implement, test_author, spec gate e
robustez continuam passando.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Dívida residual
Sandbox/git/filesystem ainda aparecem no baseline de nodes e ficam para uma
próxima rodada.

## Validação

```bash
python -m pytest tests/test_llm_service_stack.py tests/test_llm_robustness.py -q
python scripts/architecture_check.py
```
