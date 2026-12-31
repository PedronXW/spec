# F-058 — Repositórios externos e services

## Contexto

Services ainda chamavam diretamente scanner, git, preview e fila. A regra é que
toda comunicação externa fique em repositórios, chamados por services.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** adapters externos atrás de repositórios,
  **para** que services não dependam de SDK/integração concreta.
- <U-002> **Como** mantenedor, **quero** trocar git/scanner/preview/fila sem
  alterar regra de negócio.

## Critérios de aceite

- AC-001 — [U-001] Existem repositórios externos para git/GitHub, scanner de
  repositório, preview e fila Celery.
- AC-002 — [U-002] Services de projeto, review, preview e demanda chamam esses
  repositórios em vez de importar `app.projects.scanner`, `app.runner.git_ops`,
  `app.preview.local` ou `app.jobs.tasks` diretamente.
- AC-003 — [U-001] Nenhum service importa diretamente os adapters externos
  citados; o gate de arquitetura continua verde.
- AC-004 — [U-002] A suíte existente de projetos, review, preview e demandas
  continua verde.
- AC-005 — [U-002] `docs/features/F-058-external-repositories.md` cita os ACs.

## Suposições

- A-001 — LLM/sandbox/filesystem dos nodes ficam para a spec do pipeline. — confirmada
- A-002 — Contratos públicos não mudam. — confirmada
