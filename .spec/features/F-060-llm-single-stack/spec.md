# F-060 — LLM único via repository/service

## Contexto

Os nodes importavam `app.integrations.llm` e `app.integrations.telemetry`
diretamente. A comunicação externa deve ficar em repositórios e services.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** um único caminho de LLM, **para** não
  duplicar client/provider no pipeline.
- <U-002> **Como** mantenedor, **quero** observabilidade atrás de service,
  **para** nodes não dependerem do SDK.

## Critérios de aceite

- AC-001 — [U-001] `repositories/external/llm.py` e `services/llm.py` formam a
  fachada única usada pelos nodes.
- AC-002 — [U-002] `services/observability.py` expõe o tracer usado pelos nodes.
- AC-003 — [U-001] Nodes não importam `app.integrations.llm` nem
  `app.integrations.telemetry`.
- AC-004 — [U-001] Testes de LLM/pipeline continuam verdes.
- AC-005 — [U-002] `docs/features/F-060-llm-single-stack.md` cita os ACs.

## Suposições

- A-001 — Sandbox/git/filesystem dos nodes ficam como dívida residual no
  baseline, fora do escopo desta feature. — confirmada
- A-002 — Contratos de estado do pipeline não mudam. — confirmada
