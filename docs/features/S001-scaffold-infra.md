# S001 — Scaffold e infra base

Feature que estabelece a base do projeto `demand-pipeline`: estrutura de pastas,
configuração via Pydantic Settings, app FastAPI com health check e testes de
fumaça. Sem serviços externos (DB/Redis provisionados em S002+).

## Critérios de aceite implementados

- **AC-001** — Estrutura de pastas `app/{api/routes,api/schemas,cli,domain,services,repositories,db,pipeline,jobs,runner,integrations,config}` criada e `pyproject.toml` declara o projeto. _(dono: T-SKEL)_
- **AC-002** — `app/config/settings.py` (Pydantic Settings) carrega `DATABASE_URL`, `REDIS_URL`, `LLM_MODEL`, `JWT_SECRET` e `OTEL_SERVICE_NAME` de env; `.env.example` documenta as variáveis. _(dono: T-CONF)_
- **AC-003** — App FastAPI inicia e `GET /health` responde `200` com `{"status": "ok"}`. _(dono: T-API)_
- **AC-004** — Teste de fumaça `tests/smoke/test_health.py` valida o health endpoint e roda via `pytest` (4 testes passando). _(dono: T-TEST)_

## Notas

- Stack segue `docs/DESIGN.md` (D1–D24): Python 3.12, FastAPI, Pydantic v2,
  OpenTelemetry/Langfuse (config exposta em Settings), JWT/RBAC em fases
  seguintes.
- `.venv/` local na worktree para execução dos testes (não versionado).
- Próximas features: S002 (Auth + RBAC + Company), S003 (onboarding de projetos).