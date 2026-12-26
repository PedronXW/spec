# F-043 — Evidence UI

## Histórias de usuário
- <U-001> **Como** dev, **quero** ver eventos/evidence por run na UI, **para** auditar entregas.
- <U-002> **Como** operador, **quero** acesso a partir do projeto, **para** navegar rápido.

## Critérios de aceite
- AC-001 — [U-001] Página de evidências consulta `listEvents` e `getRunEvidence`.
- AC-002 — [U-001] Página exibe status/veredito, artefatos e achados.
- AC-003 — [U-002] Endpoints/tipos existem no client e há link do projeto para evidências.

## Suposições
- A-001 — UI consome API existente (events/evidence). — confirmada
- A-002 — Página Next.js client component. — confirmada
- A-003 — Testes estáticos validam contrato da UI; eslint foi executado. — confirmada
