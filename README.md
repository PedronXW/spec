<div align="center">

# Demand Pipeline

**Plataforma de codegen multi-projeto**: uma demanda entra, a esteira entende o
projeto, gera plano + critérios de aceite, implementa no sandbox, escreve e roda
testes, executa revisões automáticas, abre o PR no GitHub e entrega para revisão
humana — com ambiente de preview e merge configurável.

[Arquitetura](#arquitetura) · [Começar](#comecando) · [Fluxo](#o-fluxo) · [API](#api) · [Painel web](#painel-web-frontend) · [Roadmap](#roadmap)

</div>

---

## Visão geral

O **Demand Pipeline** automatiza o ciclo completo de desenvolvimento de uma
demanda:

1. **Recebe a demanda** (via API ou painel web).
2. **Classifica** setor, projeto e tipo (`dev`, `ml`, `data_engineering`).
3. **Injeta o contexto do projeto** — design patterns (índice do scan),
   `review_slugs` (revisões selecionadas do projeto) e regras de aprovação/revisão.
4. **Executa a esteira** com LangGraph:
   - define o que fazer + **critérios de aceite**;
   - escreve **testes** cobrindo cada critério;
   - **implementa** em sandbox isolado;
   - roda **bateria de revisões automáticas** configuráveis;
   - verifica testes verdes e abre o **PR no GitHub** (ou cria o repositório, privado).
5. **Revisão humana**: produto/design validam a funcionalidade (preview + traces),
   dev revisa o código com a explicação. **Aprovar** → merge conforme a política.

## Stack

**Backend** · Python 3.12 · FastAPI · LangGraph · SQLAlchemy · Postgres · Redis ·
Celery · PyGithub · LangChain + Ollama (LLM agnóstico) · OpenTelemetry + Langfuse ·
Pydantic v2 · JWT + RBAC + Company.

**Frontend** · Next.js 16 (App Router) · TypeScript · Tailwind CSS · NextAuth/Auth.js · TanStack Query.

## Começando

### Pré-requisitos

- Python ≥ 3.12
- Node.js ≥ 20
- [Ollama](https://ollama.com) (com um modelo, ex. `qwen2.5-coder`) — ou outro
  LLM via `LLM_PROVIDER`
- Postgres + Redis (ou via Docker)
- (Opcional) Token do GitHub para PR real / criação de repositórios

### 1. Backend

```bash
# dependências
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# configuração
cp .env.example .env
# edite o .env (banco, LLM, GitHub...)

# cria as tabelas
python -c "from app.db.session import Base, engine; import app.db.models; Base.metadata.create_all(engine)"

# sobe a API (porta 8000)
uvicorn app.main:app --reload --port 8000

# em outro terminal: worker da esteira (Celery)
celery -A app.jobs.celery_app.celery_app worker --loglevel=info --concurrency=1
```

### 2. Frontend (painel web)

```bash
cd frontend
npm install
cp .env.local.example .env.local   # ajuste NEXT_PUBLIC_API_URL e NEXTAUTH_SECRET
npm run dev                         # http://localhost:3000
```

O painel usa um proxy (`/api/backend/*`) para a API — sem conflito de CORS.

### Subida com Docker Compose (tudo em um comando)

Com Docker + Compose v2 e o **Ollama rodando no host** (`:11434`), suba a stack
completa — Postgres, Redis, Langfuse, backend, worker e frontend:

```bash
cp .env.example .env   # ajuste JWT_SECRET, GITHUB_TOKEN, NEXTAUTH_SECRET
docker compose up --build
```

Endpoints: API `http://localhost:8000/docs` · painel `http://localhost:3001` ·
Langfuse `http://localhost:3000`. Portas: postgres `5433`, redis `6379`,
langfuse `3000`, backend `8000`, frontend `3001`. O Ollama é alcançado via
`host.docker.internal:11434` (fica fora do compose). Detalhes em
[`docs/features/F-001-compose-full-stack.md`](./docs/features/F-001-compose-full-stack.md).

> O compose ocupa a porta `3000` (Langfuse) e `5433` (Postgres) — pare o dev
> local (`uvicorn`/`npm run dev`/containers antigos) antes de subir.

### 3. Testes e qualidade

```bash
# backend
pytest                          # suíte de testes
ruff check app/ tests/          # lint
mypy app/                       # typecheck

# frontend
cd frontend && npm run lint && npm run build
```

## O fluxo

```
criar empresa → criar projeto → criar demanda → iniciar desenvolvimento
   └─ esteira (LangGraph, via Celery):
      created → queued → classified → knowledge_ready → analyzed
      → implemented → tests_authored → verified → pr_ready → reviewed
   └─ revisão humana: in_review → approved | rejected
```

Estados de falha (não-terminais): `verified_failed`, `pr_failed`, `review_failed`.

### Criação de repositório na plataforma

Ao criar um projeto, você pode **criar o repositório direto na plataforma**
(privado por padrão, controlado por `GITHUB_REPOS_PRIVATE`):

```json
POST /projects
{
  "name": "Meu Projeto",
  "type": "dev",
  "create_repo": {
    "name": "meu-projeto",
    "description": "criado pela plataforma",
    "private": true
  }
}
```

### PR no GitHub

Com `GITHUB_PROVIDER=github` e `GITHUB_TOKEN`, a esteira abre um **PR real** no
repo (ou no repo recém-criado). Com `GITHUB_PROVIDER=local`, cria branch num repo
local (útil para testes).

## API

Documentação interativa (Swagger) disponível em `http://localhost:8000/docs`.

| Área | Endpoints |
|------|-----------|
| **Auth** | `POST /auth/register` · `POST /auth/login` · `GET /users/me` |
| **Company** | `POST/GET /company/members` |
| **Projetos** | `POST/GET /projects` · `GET/DELETE /projects/{id}` · `POST /projects/{id}/scan` · `GET/PUT /projects/{id}/config` · `GET/POST /projects/{id}/members` |
| **Demandas** | `POST/GET /demands` · `GET /demands/{id}` · `POST /demands/{id}/start` · `POST /demands/{id}/preview/start|stop` · `POST /demands/{id}/review/start|approve|reject` |
| **Revisões** | `POST /review-types/seed` · `GET/POST /review-types` · `PUT /review-types/{slug}` |
| **Health** | `GET /health` |

### Exemplo rápido (curl)

```bash
# criar empresa (owner) + login
curl -X POST http://localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"voce@empresa.com","password":"senha-forte","company_name":"Minha Empresa"}'

TOKEN=...   # do access_token retornado

# criar projeto apontando para um repo existente
curl -X POST http://localhost:8000/projects \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"name":"Core","repo_url":"https://github.com/sua-org/seu-repo","type":"dev"}'

# escanear (gera índice de patterns/estilos)
curl -X POST http://localhost:8000/projects/{id}/scan -H "Authorization: Bearer $TOKEN"

# criar e disparar uma demanda
curl -X POST http://localhost:8000/demands \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"title":"Implementar endpoint X","description":"...","project_id":"{id}"}'
curl -X POST http://localhost:8000/demands/{id}/start -H "Authorization: Bearer $TOKEN"

# revisão humana
curl -X POST http://localhost:8000/demands/{id}/review/start  -H "Authorization: Bearer $TOKEN"
curl -X POST http://localhost:8000/demands/{id}/review/approve -H "Authorization: Bearer $TOKEN"
curl -X POST http://localhost:8000/demands/{id}/review/reject \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"feedback":"precisa de ajustes"}'
```

## Painel web (frontend)

O painel cobre o ciclo completo de operação:

- **Login / Registro** (NextAuth contra a API; cria empresa + owner)
- **Dashboard** — resumo de demandas por estado e alertas de falha
- **Projetos** — criar (com opção de **criar repositório privado**), scan, config
  (`review_slugs`, `merge_policy`, visibilidade do repo), membros
- **Demandas** — criar, disparar, acompanhar a **timeline da esteira** (polling),
  ver ACs, testes, PR, revisão automática, **preview** e **aprovar/rejeitar** com feedback
- **Revisões automáticas** — listar/seedar/editar os ReviewTypes da bateria
- **Membros** — gerenciar acessos da empresa

## Arquitetura

```
┌─────────────┐      ┌──────────────────────────────────────────────┐
│  Frontend    │      │  Backend (FastAPI + LangGraph in-process)      │
│  Next.js 3000│────▶│  /api/backend/* (proxy) → API :8000            │
└─────────────┘      │   ├─ Auth / RBAC / Company (JWT)               │
                     │   ├─ Projects (scan / onboarding / create-repo) │
                     │   ├─ Demands + esteira LangGraph                │
                     │   └─ Review types + revisão humana              │
                     └────────────┬───────────────────────────────────┘
              Redis (broker)      │        Postgres (estado/checkpoints)
          Celery worker ──────────┴──────▶ GitHub (PR / repos)
                                              Ollama (LLM) · Langfuse (traces OTel)
```

Camadas **Controller → Service → Repository**; a esteira LangGraph é orquestrada
por `PipelineService`; cada nó chama services/repos (nunca DB direto na rota).

## Observabilidade

- **OpenTelemetry** instrumenta FastAPI, SQLAlchemy, Celery e os nós do grafo.
- **Langfuse** recebe os traces (via OTLP) e alimenta a revisão funcional.

## Roadmap

O desenvolvimento segue o fluxo **spec-anchored** (skill `/specs`): cada feature é
uma worktree → testes → implementação → deep review → commit. Features entregues:
S001–S013 (esteira completa) + F1 (gaps de API p/ frontend) + F2 (criação de repo
privado). Detalhes em [docs/DESIGN.md](./docs/DESIGN.md).

## Documentação

- [Design e decisões (D1–D24)](./docs/DESIGN.md) — arquitetura, decisões, roadmap e pendências.
- [Frontend](./frontend/README.md) — detalhes do painel web.

## Licença

Privado / interno.
