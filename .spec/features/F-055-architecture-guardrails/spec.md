# F-055 — Guardrails de arquitetura

## Contexto

O refactor Controller → Service → Repository precisa de um gate mecânico para
não regredir. Hoje nada impede uma rota de importar ORM, um service de abrir
sessão ou um nó do pipeline de chamar SDK externo.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** um gate que detecte violações de camada,
  **para** impedir regressões durante o refactor.
- <U-002> **Como** time, **quero** que violações atuais sejam registradas como
  baseline, **para** reduzir dívida sem bloquear tudo de uma vez.

## Critérios de aceite

- AC-001 — [U-001] `scripts/architecture_check.py` analisa imports via AST e
  detecta violações por camada: rotas sem DB/SDK, services sem sessão/ORM,
  nodes sem DB/SDK externo e ORM só em `app/repositories`/`app/db`.
- AC-002 — [U-002] O baseline `.architecture-baseline.txt` registra as violações
  atuais; o repositório atual passa no gate.
- AC-003 — [U-001] Uma violação nova e não registrada faz o script sair 1,
  apontando arquivo e import.
- AC-004 — [U-001] `scripts/quality.sh` executa o architecture check.
- AC-005 — [U-002] `docs/features/F-055-architecture-guardrails.md` cita cada AC.

## Suposições

- A-001 — O baseline é reduzido por specs seguintes; nesta feature só criamos o
  mecanismo e congelamos a dívida atual. — confirmada
- A-002 — A checagem é estática (AST), sem executar imports. — confirmada
