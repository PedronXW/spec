<div align="center">

# Demand Pipeline - Projeto Público Em Desenvolvimento

**Entrega de software com IA com prova e governança.**

Uma demanda entra. A plataforma gera spec, testes, execução verificada e um
**evidence pack auditável**. A revisão é registrada; o merge continua humano.

[Arquitetura](#arquitetura) · [Começar](#começando) · [API](#api) · [CLI](#cli) · [Qualidade](#qualidade) · [Segurança](#segurança-e-tenancy)

</div>

---

## O que é

**Demand Pipeline** é uma plataforma multi-tenant para transformar demandas em
entregas verificáveis:

- **Company Workspace:** a empresa configura políticas (docs, testes, revisão,
  segurança e ambiente) e recebe um PR com evidência auditável para revisão.
- **Developer Assist:** o dev usa o Reviewer no PR/CLI/IDE, guiado pelo padrão
  da empresa.
- **Evidence Pack:** eventos append-only, artefatos, veredito, hash e metadados
  de execução.

> **Princípio:** o agente de código é commodity; a camada durável é a de
> **verificação, evidência e governança**.

---

## Status

Este repositório contém o **backend, CLI e extensão VS Code**. O frontend web foi
removido.

**Validado**
- Suíte completa de testes (`pytest`) e `ruff`.
- Guardrails de arquitetura (`scripts/architecture_check.py`).
- Constituição do produto com scans executáveis (`specs constitution scan`).
- Fluxos in-process: FastAPI, DB, event store, delivery API, auth, tenancy,
  tokens e SCIM.

---

## Arquitetura

```
Demanda + políticas da empresa
        │
        ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ Spec (Oracle) │──▶│ Planner       │──▶│ Executor      │
└───────────────┘   └───────────────┘   └───────────────┘
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ Reviewer      │◀─▶│ Ledger        │──▶│ Humano        │
│ (Smith/LLM)   │   │ (eventos)     │   │ revisa/merge  │
└───────────────┘   └───────────────┘   └───────────────┘
```

**Camadas**
- **api:** controllers FastAPI, schemas e dependências de auth/tenant.
- **services:** casos de uso, RBAC, delivery agents e dados do pipeline.
- **repositories:** persistência SQLAlchemy e adapters externos (LLM, git,
  sandbox, scanner, preview, fila, telemetry).
- **domain:** contratos versionados, enums e regras puras.
- **db:** models, sessão, UnitOfWork e checkpointer.
- **pipeline:** grafo LangGraph, estado e nodes.
- **jobs:** tasks Celery.
- **cli:** cliente HTTP da plataforma.

**Módulos**
```
app/
  api/            # rotas FastAPI
  services/       # casos de uso + delivery_agents
  repositories/   # persistência + external adapters
  domain/         # contratos/enums/regras
  db/             # models/sessão/uow/checkpoint
  pipeline/       # grafo + nodes
  jobs/           # Celery
  cli/            # CLI
```

**Infra:** FastAPI + Celery + Postgres + Redis + sandbox Docker +
OpenTelemetry/Langfuse. LLM via Ollama, OpenRouter, OpenAI ou Bedrock, com
fallback configurável.

---

## Começando

### Pré-requisitos
- Python ≥ 3.12
- Docker + Compose v2 (infra e sandbox)
- Ollama (dev) ou provider compatível

### Opção A — Docker Compose
```bash
cp .env.example .env
docker compose up -d --build
curl -f http://localhost:8000/health
```

Serviços: Postgres (`5433`), Redis (`6379`), Langfuse (`3000`), API (`8000`) e
worker. O Ollama roda no host via `host.docker.internal:11434`.

### Opção B — Desenvolvimento local
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env
python -c "from app.db.session import Base, engine; import app.db.models; Base.metadata.create_all(engine)"

uvicorn app.main:app --reload --port 8000
# em outro terminal
celery -A app.jobs.celery_app.celery_app worker --loglevel=info --concurrency=1
```

---

## API

Documentação interativa: `http://localhost:8000/docs`.

**Auth**
- `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/change-password`
- `GET /users/me`

**Tenancy/projetos**
- `GET/POST /projects`, `GET/DELETE /projects/{id}`
- `GET/PUT /projects/{id}/config`
- `POST /projects/{id}/scan`
- `GET/POST /projects/{id}/members`

**Demandas**
- `POST/GET /demands`, `GET /demands/{id}`
- `POST /demands/{id}/start`
- `POST /demands/{id}/spec/approve`
- `POST /demands/{id}/preview/start`, `/preview/stop`
- `POST /demands/{id}/review/start`, `/review/approve`, `/review/reject`

**Delivery**
- `POST /projects/{id}/deliveries` — roda Oracle → Planner → Reviewer → Executor,
  grava eventos e retorna expectation/plan/verdict/applied.

**Eventos/evidência**
- `POST /events`
- `GET /projects/{id}/events?run_id=...`
- `GET /projects/{id}/runs/{run}/evidence`

**Tokens**
- `POST/GET /tokens`, `GET /tokens/whoami`, `DELETE /tokens/{id}`

**SCIM**
- `GET/POST /scim/v2/Users`, `DELETE /scim/v2/Users/{id}`

---

## CLI

```bash
python -m app.cli whoami --token "$DP_TOKEN" --base http://localhost:8000
python -m app.cli events --project <project_id> --run <run_id>
python -m app.cli evidence --project <project_id> --run <run_id>
```

`DP_TOKEN` e `DP_BASE_URL` também podem vir do ambiente.

---

## Extensão VS Code

`vscode-extension/` traz uma extensão fina com comandos:
- `Demand Pipeline: Who am I`
- `Demand Pipeline: Evidence`

Ela chama o CLI `dp` com `DP_TOKEN`/base configurados no editor.

---

## Fluxo `/spec` (desenvolvimento)

O projeto é desenvolvido com o fluxo **spec-anchored** em `.spec/`:

```bash
specs status
specs spec-open "<nome>" <slug>
specs gate <feature> spec|tests|implement|docs|review
specs constitution scan
specs commit <feature> --approve
```

Cada feature tem ACs provados por testes; o “pronto” é exit code, não opinião.

---

## Segurança e tenancy

- Multi-tenant `Organization → Workspace → Project`.
- `Company` é alias de `Organization`; `company_id` é a coluna canônica de tenant.
- RBAC por membership de organização/workspace/projeto.
- Headers `X-Org-Id`/`X-Workspace-Id` validados contra memberships.
- Tokens com hash, escopo e expiração.
- Sandbox sem rede por padrão; path traversal bloqueado; segredos fora do código.
- **Sem merge automático**; o gate humano final permanece.
- Supabase SSO e provisionamento SCIM.

---

## Configuração (principais variáveis)

| Grupo | Variáveis |
|---|---|
| App | `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`, `CORS_ORIGINS`, `ARTIFACT_LANGUAGE` |
| Auth | `AUTH_PROVIDER` (`local`/`supabase`), `SUPABASE_JWT_SECRET`/`SUPABASE_JWKS_URL` |
| LLM | `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_FALLBACK_PROVIDERS`, `LLM_MODEL_<STAGE>` |
| Providers | `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `BEDROCK_REGION` |
| GitHub | `GITHUB_TOKEN`, `GITHUB_API_URL`, `GITHUB_PROVIDER` |
| Verify | `VERIFY_SERVICES`, `VERIFY_BUILD`, `VERIFY_SMOKE`, `VERIFY_MIN_COVERAGE` |

Veja `.env.example` para a lista completa.

---

## Qualidade

```bash
pytest -q
ruff check app tests scripts
python scripts/architecture_check.py
python scripts/constitution/check_rules.py
for c in secrets logs provider_keys gate tenant sandbox data ops route_auth auth language evidence; do
  python scripts/constitution/checks.py "$c"
done
```

O atalho `PYTHON=.venv/bin/python bash scripts/quality.sh` roda lint, testes,
arquitetura e constituição. O CI em `.github/workflows/ci.yml` usa o mesmo script.

---

## Estrutura do repositório

```
app/               # backend (API, services, repositories, pipeline, jobs)
tests/             # pytest (unit/integration/in-process E2E)
scripts/           # qualidade, arquitetura, constituição e self-host
docs/              # features e decisões
.spec/             # fluxo spec-anchored
vscode-extension/  # extensão fina (CLI)
docker/            # Dockerfiles auxiliares
docker-compose.yaml
Dockerfile
```
