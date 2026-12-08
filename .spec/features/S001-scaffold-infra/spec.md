# S001 — Scaffold e infra base

## Histórias de usuário
- U-001 — **Como** um dev do projeto, **quero** que o repositório tenha uma estrutura organizada (controller → service → repository) e um `pyproject.toml` configurado, **para** desenvolver as próximas features (S002+) sobre uma base consistente.
- U-002 — **Como** um dev, **quero** carregar a configuração do app a partir de variáveis de ambiente via Pydantic Settings, **para** parametrizar DB, Redis, LLM, JWT e OTel sem tocar no código.
- U-003 — **Como** um dev, **quero** que o app FastAPI inicie e exponha um endpoint de health, **para** confirmar que a base sobe de um único comando e que os testes rodam.

## Critérios de aceite
> Critérios são registrados mecanicamente em `criteria.reg`. Aqui, por legibilidade.

- AC-001 — [U-001] O repositório tem a estrutura de pastas `app/{api/routes,api/schemas,cli,domain,services,repositories,db,pipeline,jobs,runner,integrations,config}` e um `pyproject.toml` declarando o projeto.
- AC-002 — [U-002] Existe uma classe de Settings (Pydantic) que carrega `DATABASE_URL`, `REDIS_URL`, `LLM_MODEL`, `JWT_SECRET` e `OTEL_SERVICE_NAME` de env, com defaults/documentação em `.env.example`.
- AC-003 — [U-003] O app FastAPI inicia e `GET /health` responde `200` com um payload indicando estado `ok`.
- AC-004 — [U-003] Um teste de fumaça (`tests/smoke/`) valida o health endpoint e roda via `pytest`.

## Suposições
- A-001 — Ferramentas de qualidade (ruff, mypy) são adicionadas como dev-dependencies e configuradas no `pyproject.toml`. — confirmada
- A-002 — Postgres, Redis e os demais serviços externos são provisionados em fases posteriores (S002+); nesta spec a base é o esqueleto + health. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: estrutura de pastas e stack conforme `docs/DESIGN.md` (D1–D24). — confirmada