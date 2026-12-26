# F-026 — Oráculo (ExpectationPack)

## Histórias de usuário
- <U-001> **Como** plataforma, **quero** que o Oráculo traduza a demanda/spec em um `ExpectationPack`, **para** fixar o que deve ser entregue.
- <U-002> **Como** operador, **quero** que políticas (capabilities, idioma, gate) acompanhem a expectativa, **para** guiar a entrega.

## Critérios de aceite
- AC-001 — [U-001] `expectation_from_state` gera `ExpectationPack` com demand_id, summary e ACs a partir do estado/spec.
- AC-002 — [U-002] Policies incluem capabilities (defaults+overrides), artifact_language, require_spec_approval e merge_policy=manual.
- AC-003 — [U-001] Definition of done, contratos e riscos são derivados; ausência de AC gera `OracleError`.

## Suposições
- A-001 — Fonte: `PipelineState`/`Analysis` existentes; sem LLM nesta spec. — confirmada
- A-002 — Policies vêm de knowledge (capabilities/idioma/spec approval). — confirmada
- A-003 — Merge é sempre manual (sem auto-merge). — confirmada
- A-004 — DoD é derivado dos ACs (id/título/descrição). — confirmada
