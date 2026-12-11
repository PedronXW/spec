# Design Document — Demand Pipeline

Pipeline multi-projeto que recebe uma demanda, entende de qual setor é, qual
projeto envolve e qual o tipo (dev, ml, data_engineering), injeta os design
patterns e as especificações de desenvolvimento/aprovação de mudança/revisão do
projeto, e executa a esteira completa de desenvolvimento até deixar a mudança
disponível para revisão humana com evidências.

Status: **aprovado** — documenta decisões fechadas antes do desenvolvimento.

---

## 1. Visão geral

O sistema resolve o ciclo:

1. **Recebe uma demanda** (via REST API ou CLI).
2. **Autentica e autoriza** via JWT + RBAC dentro de uma **Company**
   (`Company → Users → ProjectMemberships`).
3. **Classifica**: setor, projeto (contra um registry) e tipo de demanda
   (`dev`, `ml`, `data_engineering`).
4. **Recupera conhecimento**: design patterns/estilos do projeto (índice do scan)
   + `review_slugs` (revisões/prompts selecionados do projeto, do catálogo por empresa) +
   regras específicas do projeto/tipo.
5. **Executa a esteira LangGraph** em background (via Celery):
   - Analisa o que precisa ser feito + define **critérios de aceite (ACs)**;
   - Escreve **testes** cobrindo todos os ACs;
   - **Implementa** a demanda em um sandbox Docker (repo clonado);
   - Passa por uma **bateria de revisões automatizadas configuráveis**;
   - **Verifica** que todos os testes estão verdes/ACs cumpridos;
   - Abre um **PR no GitHub** com branch própria + explicação do que/porquê.
6. **Disponibiliza para revisão**: ao iniciar a revisão, sobe um **ambiente de
   preview** (app real do branch) + **traces Langfuse (via OpenTelemetry)** —
   produto/design revisam a funcionalidade (quando aplicável) e o dev revisa o
   código com a explicação.
7. **Aprovação**: merge do PR conforme política configurável por projeto;
   rejeição devolve feedback à esteira.

## 2. Decisões registradas (sumário)

| # | Decisão |
|---|---------|
| D1 | Stack: Python 3.12 + FastAPI + Typer + LangGraph + SQLAlchemy/Alembic + Postgres + Redis + Celery + Docker + PyGithub. |
| D2 | LLM agnóstico via LangChain; default local com **Ollama (`qwen2.5-coder`)**. |
| D3 | Entrada de demandas: **REST API + CLI mínima**. |
| D4 | Execução: **runner em cloud abrindo branch/PR** no repo-alvo. |
| D5 | Knowledge base **híbrido**: scan do repo + `.spec/*.md` curados com precedência. |
| D6 | Revisão humana = **ambiente de preview + Langfuse traces + review UI** (produto/design validam funcionalidade quando aplicável; dev revisa código + explicação). |
| D7 | Alvo de PR: **GitHub**. |
| D8 | Persistência: **Postgres + SQLAlchemy** (company, users, projetos, demandas, jobs, reviews, índice, checkpoint). |
| D9 | Sandbox de execução: **Docker container por run** (repo clonado, edições do agente, testes). |
| D10 | Multi-projeto: projetos são **adicionados na base**, recebem configuração e o onboarding dispara o **scan de patterns/estilos**. |
| D11 | Onboarding via **CLI + API + scan automático**. |
| D12 | Scan de patterns/estilos roda **só no onboarding** (re-scan manual via endpoint/comando; sem webhook de push na v1). |
| D13 | Revisões/prompts do projeto são selecionadas de um **catálogo por empresa** (`ReviewType.company_id`) e guardadas em `ProjectConfig.review_slugs`. |
| D14 | Regras de aprovação/revisão **variam por projeto e por tipo de demanda**: `ml`/`data_engineering` **não** exigem review de produto/design (sem alteração de UX/UI). |
| D15 | Merge do PR: **configurável por projeto** (auto via API GitHub vs apenas sinalizar). |
| D16 | **Controller → Service → Repository** em todas as camadas. |
| D17 | API REST e LangGraph no **mesmo serviço**; o usuário cria a tarefa e ao **disparar o início do desenvolvimento** um **job Celery** é enfileirado e a esteira roda em background. |
| D18 | Job executor: **Celery** (broker Redis). |
| D19 | **Auth + RBAC + Company**: JWT (login/refresh, senha hash bcrypt), `Company → Users → ProjectMemberships`, roles `owner | admin | member`, multi-tenancy isolado. |
| D20 | **Revisão automática configurável**: `ReviewType` na base (CRUD protegido), seed com 6 bases portadas do fluxo `/specs`, `ProjectReviewConfig` (quais/ordem/severidade bloqueante). |
| D21 | **Preview environment**: `PreviewProvider` (ABC) + `LocalDockerProvider` v1 (nginx basic-auth, token por demanda); sobe ao iniciar revisão, destrói ao aprovar/rejeitar; **falha bloqueia a revisão**. |
| D22 | **Observabilidade**: OpenTelemetry SDK (traces+metrics) exportando via **OTLP direto para o Langfuse** (backend único); instrumenta FastAPI, SQLAlchemy, Celery, LangGraph, HTTP. |
| D23 | **Pydantic v2** em toda a camada: schemas de API, structured output dos nós (`analyze`, `review_battery`), config via `pydantic-settings`. |
| D24 | Desenvolvimento do projeto segue o fluxo **spec-anchored** (skill `/specs`): uma feature = uma worktree = um diff = um commit, com gates mecânicos. |

## 3. Arquitetura

```
                    ┌──────────────────────────── app ───────────────────────────┐
 CLI/HTTP → FastAPI │ JWT → CurrentUser → RBAC guards · schemas Pydantic          │
                    │ /auth · /company · /members · /projects · /demands ·        │
                    │ /review-types · POST /demands/{id}/start → Celery queued    │
                    │ GET /demands/{id}/status · review UI · projects onboarding  │
                    └──────────────────────────────┬──────────────────────────────┘
                          Redis (broker)          Celery worker → LangGraph esteira
                          ┌───────────────────────┴───────────────────────────┐
                          │ classify → knowledge → analyze → test_author       │
                          │ → implement → review_battery → verify → PR         │
                          └───┬────────────┬──────────────┬───────────┬─────────┘
                           Postgres       Docker        GitHub     preview env
                        (company/users, sandbox/run   branch+PR   (LocalDocker
                        projetos, demandas,  (edits+     +webhook   nginx basic-auth)
                        jobs, reviews,       testes)
                        ReviewType, index)
                                  ┌─────────────────────────────────────────────┐
                                  │ OTel SDK (FastAPI, SQLAlchemy, Celery,       │
                                  │ LangGraph, HTTP) → OTLP → Langfuse → UI     │
                                  └─────────────────────────────────────────────┘
```

- **Serviço único**: FastAPI hospeda as rotas e o grafo LangGraph roda **in-process**
  a partir das tasks Celery (o worker é o mesmo app).
- **Redis** é o broker do Celery.
- **Postgres** guarda estado de negócio e funciona como checkpointer do LangGraph.

## 4. Fluxo de estados da esteira

```
created
  → queued            (job Celery enfileirado)
    → classified      (setor, projeto, tipo)
      → knowledge_ready (patterns/estilos + review_slugs + regras)
        → analyzed    (o que fazer + critérios de aceite)
          → tests_authored (testes cobrindo todos os ACs)
            → implemented  (sandbox Docker)
              → reviewed   (bateria de revisões configuráveis)
                → verified  (todos os testes verdes + ACs cobertos)
                  → pr_ready (branch + PR no GitHub + explicação)
                    → in_review (preview env + Langfuse traces + review UI)
                      → approved | rejected
```

`rejected` → feedback volta para a esteira (re-análise).

## 5. Componentes

### 5.1 Auth + RBAC + Company (`services/auth.py`, `services/rbac.py`)
- **JWT**: login/refresh; senha com hash **bcrypt**; `CurrentUser` via middleware.
- **Modelo**: `Company` → `Users` (com `company_role`) → `ProjectMemberships`
  (com `role`).
- **Roles**:
  - **owner**: gerencia membros, cria admins, cria projetos, concede acesso,
    config total (incl. revisões);
  - **admin**: dá/revoga acesso e configura projetos dentro da company; não
    cria admins;
  - **member**: cria demandas, inicia desenvolvimento, revisa.
- **Permissions** (checks nas services):
  - `project:configure_reviews` → owner/admin do projeto;
  - `review:type_manage` (criar/editar/seed ReviewTypes) → owner da company ou
    admin delegado;
  - `demand:create/start/review` → membros da company com acesso ao projeto.
- **Multi-tenancy**: cada Company é totalmente isolada (membro não vê dados de
  outra company).

### 5.2 Onboarding multi-projeto (`projects/`)
- `project add <repo-url> [--type dev|ml|data]` via CLI/API:
  clona o repo, roda o **scan de patterns/estilos** (README, `ARCHITECTURE.md`,
  `docs/`, `.spec/*.md`, layout/deps), gera o índice de conhecimento e **ativa**
  o projeto.
- `ProjectConfig` (campos no Postgres):
  - `review_slugs: list[str]` — revisões/prompts selecionados do catálogo da empresa (`ReviewType.company_id`);
  - regras por tipo de demanda (`dev`, `ml`, `data_engineering`):
    - `requires_product_design_review` (default **false** para `ml`/`data_engineering`);
    - `required_reviews`;
  - `merge_policy`: `auto` (API GitHub) ou `manual` (apenas sinaliza);
  - `llm_model`;
  - `preview`: `enabled`, `port`, `command`, `env`, `image` (Dockerfile),
    `health_path`, `memory/cpu`.
- Re-scan manual via endpoint/comando.

### 5.3 Esteira LangGraph (`pipeline/`)
Nós: `classify`, `knowledge`, `analyze`, `test_author`, `implement`,
`review_battery`, `verify`, `pr`.

- `classify` — LLM com output estruturado Pydantic: setor, projeto, tipo.
- `knowledge` — injeta índice do scan + `review_slugs` + regras do projeto/tipo.
- `analyze` — gera "o que precisa ser feito" + critérios de aceite (ACs)
  persistidos (structured output Pydantic).
- `test_author` — escreve testes cobrindo cada AC (framework do repo-alvo).
- `implement` — agente em sandbox Docker, implementa e roda testes.
- `review_battery` — executa os **ReviewTypes configurados** do projeto via LLM
  (output estruturado Pydantic), consolida veredito e aplica auto-fix (máx 3
  iterações); ml/dados pulam produto/design.
- `verify` — todos os testes verdes + ACs cobertos.
- `pr` — branch, commit, push, PR no GitHub com explicação do que/porquê.

### 5.4 Revisão automática configurável (`services/review_type.py`)
- **`ReviewType`** (no Postgres): `slug` unique, `name`, `description`, `prompt`,
  `focus`, `output_schema` (JSON), `blocking_severities`, `model`,
  `temperature`, `is_base`, `enabled`, timestamps.
- **Seed** (`is_base=true`): 6 tipos portados do fluxo `/specs` —
  `security`, `performance`, `correctness`, `quality`, `tests`, `compat`
  (prompts convertidos para LLM autossuficiente).
- **`ProjectReviewConfig`** (N:N `Project ⟷ ReviewType`): `order`, `enabled`,
  `blocking_severities` (override), `params` (JSON).
- `battery` no `ProjectConfig`: `max_auto_fix_iterations` (default 3).
- **`ReviewRun`** (registro de execução): `demand_id`, `review_type_id`, `status`,
  `verdict`, `findings` (JSON), `summary`, timestamps, `iteration`.
- CRUD/seed protegido por `review:type_manage`; configuração por projeto
  protegida por `project:configure_reviews`.

### 5.5 Preview environment (`preview/`)
- **`PreviewProvider`** (ABC): `start/stop/status/url`.
- **`LocalDockerProvider`** (v1): build da imagem do branch (Dockerfile do
  repo), run do app + **nginx basic-auth** (user `review`, senha = token
  aleatório por demanda), rede docker, porta host aleatória, health check.
- Ciclo: **sobe ao iniciar revisão**; **destrói ao aprovar/rejeitar**;
  **falha bloqueia a revisão** (retry manual).
- Interface idêntica para **`CloudPreviewProvider`** futuro (mesma interface,
  sem tocar a esteira).
- Sem Dockerfile ou `preview.enabled=false` → preview não disponível.

### 5.6 Jobs / Celery (`jobs/`)
- `POST /demands/{id}/start` → cria `Job` (status `queued`) → enfileira task
  Celery → worker executa a esteira LangGraph → progresso persistido.
- Tasks chamam `services` (nunca repositórios diretamente).

### 5.7 Revisão humana (`reviews/`)
- Demanda `pr_ready` fica disponível para iniciar revisão.
- Ao iniciar, **sobe o preview environment** + expõe os **traces Langfuse**
  (via OTel) da esteira.
- **Produto/design** revisam a funcionalidade (ACs, resultados de testes,
  traces, preview) **se** `requires_product_design_review`.
- **Dev** revisa o código com explicação de cada mudança (review UI).
- Aprovar → merge conforme `merge_policy`; rejeitar → feedback de volta à esteira.

## 6. Camadas (Controller → Service → Repository)

```
routes/ (controllers)  ─▶  services/ (lógica de negócio / orquestração)  ─▶  repositories/ (persistência)
        │                            │                                           │
   validação, schemas          casos de uso, regras,                  SQLAlchemy/Postgres
   HTTP/CLI adapter           chama esteira, jobs,                    (queries, models)
   (Pydantic)                integrações (github, langfuse,          + RBAC checks
                              preview, llm)                            nas services
```

- **Controllers** (`api/routes/*.py` + `cli/`): recebem input, validam com
  pydantic, delegam ao service, retornam resposta. Sem lógica de negócio.
- **Services**: `AuthService`, `CompanyService`, `DemandService`,
  `ProjectService` (onboarding/scan/config), `ReviewService`
  (lifecycle/merge/evidence), `ReviewTypeService`, `PreviewService`,
  `PipelineService` (orquestra o LangGraph), `KnowledgeService` (retrieval).
- **Repositories**: `UserRepository`, `CompanyRepository`,
  `DemandRepository`, `ProjectRepository`, `ReviewRepository`,
  `ReviewTypeRepository`, `JobRepository`, `KnowledgeIndexRepository`.
- **LangGraph**: orquestrado por `PipelineService`; nós chamam services/repos e
  integrações (nunca DB direto na rota).

## 7. Estrutura de pastas

```
app/
├── main.py                        # FastAPI entry
├── api/                           # CONTROLLERS
│   ├── routes/                    # auth, company, members, projects, demands,
│   │                              # reviews, review_types, webhooks
│   ├── schemas/                   # pydantic (requests/responses)
│   └── deps.py                    # CurrentUser, require_* (RBAC)
├── cli/                           # Typer → mesma camada service
├── domain/                        # models de negócio + enums (Pydantic + SQLAlchemy)
├── services/                      # auth, company, demand, project, review,
│                                  # review_type, preview, pipeline, knowledge, rbac
├── repositories/                  # user, company, demand, project, review,
│                                  # review_type, job, knowledge_index
├── db/                            # SQLAlchemy models, session, Alembic, seed/
├── projects/                      # scanner, index (usado por ProjectService)
├── pipeline/                      # graph.py, state.py, nodes/ (via PipelineService)
├── jobs/                          # celery_app, tasks.py (tasks chamam services)
├── runner/                        # docker_sandbox, git_ops, github
├── preview/                       # base.py (Provider ABC), local_docker.py, service.py
├── integrations/                  # llm, telemetry (OTel), langfuse, github
├── config/                        # Pydantic Settings (.env)
└── tests/                         # unit (services), integration (api→db), e2e
docker-compose.yaml                # app(+celery worker) + redis + postgres
pyproject.toml                     # deps, lint, typecheck, test config
.spec/                             # fluxo spec-anchored (skill /specs)
```

**Fluxo de chamada exemplar**:
```
POST /auth/login → JWT → CurrentUser (company_id + roles)
POST /demands/{id}/start
  → DemandController.validate() → DemandService.start(user)
     → RBAC check → cria Job (JobRepository) → enfileira Celery task
Celery worker → PipelineService.run(demand_id)
  → LangGraph esteira (OTel/Langfuse) → nós chamam services
  → progresso persistido (DemandRepository) → preview + review UI disponíveis
```

## 8. Integrações

- `integrations/llm.py` — LangChain, provider agnóstico; default Ollama
  (`qwen2.5-coder`); structured output via Pydantic.
- `integrations/telemetry.py` — inicialização do OTel SDK (traces+metrics),
  resource, exportador **OTLP**, helpers de span; instrumenta FastAPI,
  SQLAlchemy, Celery, LangGraph, HTTP.
- `integrations/langfuse.py` — backend **OTLP** do Langfuse; gera links de trace
  para a review UI.
- `integrations/github.py` — cliente PyGithub: branch, commit, push, PR, merge
  (conforme `merge_policy`), parse de webhooks.
- `runner/docker_sandbox.py` — orquestra container por run (repo clonado,
  edições do agente, execução de testes, isolado/concorrente).

## 9. Configuração

Variáveis de ambiente (`.env.example`), via **Pydantic Settings**:
- `DATABASE_URL` (Postgres), `REDIS_URL` (broker Celery)
- `LLM_PROVIDER` / `LLM_BASE_URL` / `LLM_MODEL` (Ollama default)
- `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRES_MINUTES`
- OTel/Langfuse: `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT`,
  `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST`
- `GITHUB_TOKEN`, `GITHUB_API_URL`
- `SANDBOX_IMAGE` (imagem Docker usada no runner)

## 10. Roadmap de desenvolvimento (fluxo spec-anchored `/specs`)

O desenvolvimento segue a skill `/specs`: **uma feature = uma worktree = um diff
= um commit**, com histórias (`U-###`), critérios (`AC-###`), suposições
(`A-###`) e perguntas (`Q-###`) resolvidas em F0, gates mecânicos (`specs gate`)
e aprovação do usuário antes do commit.

| fid | Feature (spec) | Escopo | Status |
|-----|----------------|--------|--------|
| **S001** | Scaffold + infra base | pyproject, compose, config Pydantic Settings, modelos SQLAlchemy, Celery, OTel SDK + Langfuse | ✅ concluída |
| **S002** | Auth + RBAC + Company | JWT login/refresh, `Company→Users→ProjectMemberships`, owner/admin/member, guards, multi-tenancy | ✅ concluída |
| **S003** | Onboarding de projetos | `project add` → clone + scan patterns/estilos → índice + `ProjectConfig` | ✅ concluída |
| **S004** | Demandas + disparo Celery | create/start/status; Job; fila | ✅ concluída |
| **S005** | Esteira LangGraph (classify/knowledge) | grafo, estado, checkpointer SQLAlchemy, tracing OTel | ✅ concluída |
| **S006** | Análise + ACs | nó `analyze`, structured output Pydantic | ✅ concluída |
| **S007** | Implementer (sandbox) | nó `implement` + `SandboxProvider` (local) | ✅ concluída |
| **S008** | Verifier (testes por AC) | nós `test_author` + `verify` (cobertura por AC + compile) | ✅ concluída |
| **S009** | GitHub PR + git_ops | `GitProvider` (local/github), nó `pr` | ✅ concluída |
| **S010** | ReviewType + seed | modelo, CRUD protegido, seed 6 bases do /specs | ✅ concluída |
| **S011** | review_battery (LLM) | nó, output estruturado, consolidação por tipo | ✅ concluída |
| **S012** | Preview environment | `PreviewProvider` + `LocalPreviewProvider` (URL+token) | ✅ concluída |
| **S013** | Review workflow + merge | start/approve/reject, merge conforme `merge_policy` | ✅ concluída |

Ordem de execução: **S001 → S002 → S003 → …**, uma spec por vez.

## 11. Estado atual (após S001–S013)

Todas as 13 features do roadmap foram implementadas, testadas (93 testes via
pytest) e publicadas na `main`. A esteira completa roda
`created → queued → classified → knowledge_ready → analyzed → implemented →
tests_authored → verified → pr_ready → reviewed → in_review → approved|rejected`,
com `verified_failed`/`review_failed`/`pr_failed` como estados de falha
não-terminais.

## 11a. Frontend (painel web) — Next.js

- **`frontend/`**: Next.js 16 (App Router) + TypeScript + Tailwind; painel de
  apoio ao consumo da API.
- **Auth**: NextAuth/Auth.js v5 com provider custom (credentials) que autentica
  contra `POST /auth/login`; sessão JWT carregando `accessToken`/`refreshToken`,
  `company_id`, `company_role` (para chamadas autenticadas à API).
- **Dados**: TanStack Query (fetch tipado em `lib/api/`, polling da esteira no
  detalhe da demanda).
- **Telas**: `/login`, `/register`, dashboard, `/projetos` (+`/[id]` com config
  e membros), `/demandas` (+`/[id]` com timeline, ACs, testes, PR, review
  automática, preview e aprovar/rejeitar), `/revisoes`, `/membros`.
- **Integração**: proxy de dev `/api/backend/* → API` via `next.config.ts`
  rewrites; backend com CORS (F1). Setup: `cd frontend && npm install &&
  cp .env.local.example .env.local && npm run dev`.

## 11b. Perguntas resolvidas (Q-###)

| Q | Resolução |
|---|-----------|
| Q-001 | ACs de teste das specs rodam com **pytest** neste repo. |
| Q-002 | Repo-alvo de teste = repo local **Python + pytest** criado para validar o ciclo e2e. |
| Q-003 | **Langfuse** como backend OTLP (self-hosted ou cloud) no ambiente de dev. |
| Q-004 | GitHub como alvo de PR (repo de teste); mockagem avaliada nas fases de PR. |
| Q-005 | Host de dev tem **Docker** acessível para sandbox (S007) e preview (S012). |
| Q-006 | **Admin** cria projetos e gerencia membros, mas **não** cria admins (só owner). |

## 12. Próximos passos / pendências

- **Merge real de PR no approve `auto`**: v1 registra `merge_result: "auto"`
  (simulação); integrar com `GitHubGitProvider` para merge real via API.
- **Provider GitHub de PR**: `GitHubGitProvider` implementado mas não testado
  (sem credenciais); validar com repo real.
- **`ProjectConfig` → seleção de ReviewTypes por projeto** (hoje a bateria usa
  todos os `enabled`).
- **Frontend**: testes automatizados (vitest/playwright), adicionar membros a
  projeto pela tela, paginação de demandas/membros.
- **Langfuse/OTel**: tracing implementado (best-effort); configurar backend real
  (host/keys + endpoint OTLP).
- **Docker preview real** (S012 v1 usa URL simulada + token) e **sandbox Docker**
  para o implementer (v1 usa provider local).
- Modelo Ollama default: `qwen2.5-coder` (precisa estar rodando local no dev).
- Fora da v1: reset de senha, confirmação de email.