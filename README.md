<div align="center">

# Demand Pipeline - Projeto Público Em Desenvolvimento

**Entrega de software com IA com prova e governança.**

Uma demanda entra. A plataforma gera spec, testes, execução verificada e um
**evidence pack auditável**. Um conselho de revisão decide; o humano faz o merge.
Sem merge automático, sem “caixa-preta”.

[Arquitetura](#arquitetura) · [Começar](#começando) · [API](#api) · [CLI](#cli) · [Qualidade](#qualidade) · [Status](#status-e-limitações)

</div>

---

## O que é

**Demand Pipeline** é uma plataforma multi-tenant para transformar demandas em
entregas verificáveis, com dois modos que compartilham o mesmo núcleo:

- **Company Workspace (entrega autônoma):** a empresa configura políticas
  (docs, testes, revisão, segurança, ambiente) e recebe um PR com evidência
  auditável para revisão humana.
- **Developer Assist (pareado):** o dev usa o **Reviewer** no PR/CLI/IDE,
  guiado pelo padrão da empresa, sem autonomia total.

> **Princípio:** o agente de código é commodity; a camada durável é a de
> **verificação, evidência e governança**. Plugue o agente que você já usa.

---

## Status e limitações

Este repositório contém o **backend, CLI, extensão VS Code e automação de
qualidade**. O frontend web foi removido.

**Validado**
- Suíte completa de testes (pytest) verde; `ruff` limpo.
- Constituição do produto com scans executáveis (`specs constitution scan`).
- Fluxos in-process reais: FastAPI, DB, event store, delivery API, tokens e SCIM.

**Ainda não validado (depende de credenciais/ambiente)**
- Supabase hospedado e chamadas reais a OpenRouter/OpenAI/Bedrock.
- Wiring completo dos novos papéis no worker legado (demand → PR real).
- Deploy/UAT/pilotos e carga/segurança.

O gate `scripts/real_gate.py` falha de propósito até as credenciais reais
existirem.

---

## Arquitetura

```
Demanda + políticas da empresa
        │
        ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ Spec (Oracle) │──▶│ Planner       │──▶│ Reviewer LLM  │
└───────────────┘   └───────────────┘   └───────────────┘
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ Reviewer      │◀─▶│ Executor      │──▶│ Ledger        │
│ (Smith)       │   │ (Neo)         │   │ (eventos)     │
└───────────────┘   └───────────────┘   └───────────────┘
        │
        ▼
┌───────────────┐
│ Humano revisa │──▶ merge
│ e faz merge   │
└───────────────┘
```

**Papéis**
- **Oracle/Spec:** `ExpectationPack` (ACs, DoD, contratos, políticas).
- **Planner (Morpheus):** `PlanDAG` (tarefas, dependências, ferramenta).
- **Executor (Neo):** aplica artefatos em árvore segura.
- **Reviewer (Smith):** determinístico + LLM em marcos; `ReviewVerdict`.
- **Ledger (Merovingian):** event store append-only, replay, evidence.
- **Humano:** aprova/rejeita e faz o merge; **merge sempre humano**.

**Módulos**
```
app/
  contracts/      # contratos versionados (Pydantic)
  events/         # ledger append-only + replay + evidence
  roles/          # oracle, morpheus, neo, smith, smith_llm, orchestrator
  auth/           # local e Supabase
  tokens/         # API tokens org/projeto/usuário
  scim/           # provisionamento SCIM
  api/            # rotas FastAPI
  pipeline/       # pipeline legado (analyze/test/implement/verify)
  runner/         # sandbox Docker, serviços, git
  db/             # modelos/sessão/reset
```

**Infra:** FastAPI + workers Celery + Postgres + Redis + object storage +
sandbox Docker + OpenTelemetry/Langfuse. Model gateway multi-provider
(OpenRouter/OpenAI/Bedrock; Ollama em dev).

---

## Começando

### Pré-requisitos
- Python ≥ 3.12
- Docker + Compose v2 (para infra e sandbox)
- Ollama (dev) ou provider compatível

### Opção A — Docker Compose (API + worker + infra)
```bash
cp .env.example .env        # ajuste JWT_SECRET, GITHUB_TOKEN, etc.
docker compose up -d --build
curl -f http://localhost:8000/health
```
Serviços: Postgres (`5433`), Redis (`6379`), Langfuse (`3000`), API (`8000`),
worker. O Ollama roda no host e é alcançado via `host.docker.internal:11434`.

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

### Qualidade
```bash
pytest -q                     # suíte completa
ruff check app tests scripts  # lint
python scripts/architecture_check.py             # guardrails de camada
PYTHON=.venv/bin/python bash scripts/quality.sh   # lint + testes + constituição + arquitetura
```

---

## API

Documentação interativa: `http://localhost:8000/docs`.

**Auth**
- `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/change-password`
  (modo local; retornam `409` se `AUTH_PROVIDER=supabase`).
- `GET /users/me`.

**Tenancy/projetos**
- `GET/POST /projects`, `GET/DELETE /projects/{id}`.
- `GET/PUT /projects/{id}/config` (políticas, idioma, capabilities).
- `POST /projects/{id}/scan`, membros do projeto.

**Delivery (novos papéis)**
- `POST /projects/{id}/deliveries` — roda Oracle→Planner→Reviewer→Executor,
  grava eventos e retorna expectation/plan/verdict/applied.

**Eventos/evidência**
- `GET /projects/{id}/events?run_id=...`
- `GET /projects/{id}/runs/{run}/evidence`

**Tokens**
- `POST/GET /tokens`, `GET /tokens/whoami`, `DELETE /tokens/{id}`.
- Tokens por org/projeto/usuário, com hash, escopos e expiração.

**SCIM**
- `GET/POST /scim/v2/Users`, `DELETE /scim/v2/Users/{id}` (token de org com
  escopo `scim:users` ou `admin`).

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
A constituição do produto (`docs/constitution.md` + espelho `.spec/constitution.md`)
tem 12 regras com scans executáveis.

---

## Segurança e tenancy

- Multi-tenant `Organization → Workspace → Project`, RBAC por membership.
- Headers `X-Org-Id`/`X-Workspace-Id` validados contra memberships.
- Tokens com hash/escopo/expiração; least privilege no GitHub token.
- Sandbox sem rede por padrão; path traversal bloqueado; segredos fora do código.
- **Sem merge automático**; gate humano final.
- Caminho enterprise: Supabase SSO, SCIM, self-host/VPC, auditoria.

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

O CI em `.github/workflows/ci.yml` roda `scripts/quality.sh`.

---

## Roadmap

1. Ligar os papéis restantes ao worker/PR legado (fluxo demand → PR real).
2. Validação real com credenciais (GitHub/Supabase/providers) via
   `scripts/real_gate.py`.
3. 3 design partners + benchmark público; primeiro pagante.
4. Self-host/VPC, SSO/SCIM enterprise, auditoria exportável.
5. Frontend web (reconstruído depois, alinhado ao novo backend).

---

## Estrutura do repositório

```
app/               # backend (API, papéis, ledger, auth, SCIM)
tests/             # pytest (unit/integration/in-process E2E)
scripts/           # qualidade, constituição, self-host, real gate
docs/              # features e decisões
.spec/             # fluxo spec-anchored
vscode-extension/  # extensão fina (CLI)
docker/            # Dockerfiles auxiliares
docker-compose.yaml
Dockerfile
```

---

## Licença

Defina a licença antes de distribuir (ex.: MIT, Apache-2.0 ou proprietária).
