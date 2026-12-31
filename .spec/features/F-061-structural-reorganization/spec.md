# F-061 — Reorganização estrutural do app

## Contexto

`app/` tinha 25 diretórios, muitos com 1–3 arquivos, misturando camadas e
conceitos. O objetivo é reduzir a navegação a poucas pastas com significado
arquitetural.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** uma árvore enxuta, **para** saber onde
  cada coisa mora.
- <U-002> **Como** time, **quero** adapters e serviços em pastas previsíveis,
  **para** reduzir imports cruzados.

## Critérios de aceite

- AC-001 — [U-001] `app/` fica com no máximo 8 subdiretórios de primeira camada.
- AC-002 — [U-001] Pacotes antigos desaparecem: `auth`, `tokens`, `events`,
  `scim`, `projects`, `runner`, `integrations`, `llm`, `roles`, `preview`,
  `contracts`, `config`.
- AC-003 — [U-002] Imports e suíte continuam funcionando; adapters externos vão
  para `repositories/external`, agentes de delivery para
  `services/delivery_agents`, contratos para `domain/contracts.py` e settings
  para `app/config.py`.
- AC-004 — [U-002] Baseline de arquitetura é regenerado.
- AC-005 — [U-001] `docs/features/F-061-structural-reorganization.md` cita os ACs.

## Suposições

- A-001 — A mudança é mecânica; comportamento e contratos de API não mudam. — confirmada
- A-002 — A limpeza de wrappers/duplicatas vem nas specs seguintes. — confirmada
