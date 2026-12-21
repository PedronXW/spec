# F-001 — Compose full stack containerizado

## Objetivo

Subir a aplicação inteira — infra (Postgres, Redis, Langfuse + ClickHouse +
MinIO), backend, worker Celery e frontend — com um único `docker compose up`.
O único serviço externo é o **Ollama** (LLM), que roda no host.

## Como subir

Pré-requisitos: Docker com Compose v2 e o Ollama rodando no host (`:11434`).

```bash
cp .env.example .env   # ajuste segredos (JWT_SECRET, GITHUB_TOKEN, NEXTAUTH_SECRET...)
docker compose up --build
```

Na primeira subida o backend cria o schema no Postgres automaticamente
(entrypoint idempotente com `Base.metadata.create_all`) — não é preciso rodar
nada à mão.

Se houver conflito de portas com infra já rodando, pare antes os containers
concorrentes (ex.: `docker stop specs-postgres` e serviços antigos de
redis/langfuse/minio que ocupem 6379/3000/9000).

## Serviços e endpoints

| Serviço            | Porta host | Porta container |
|--------------------|-----------|-----------------|
| postgres           | 5433      | 5432            |
| redis              | 6379      | 6379            |
| langfuse (web)     | 3000      | 3000            |
| langfuse-worker    | —         | —               |
| clickhouse         | 8123      | 8123            |
| minio              | 9000/9001 | 9000/9001       |
| backend (API)      | 8000      | 8000            |
| worker (celery)    | —         | —               |
| frontend           | 3001      | 3000            |

Endpoints principais:

- API + Swagger: `http://localhost:8000/docs`
- Painel web: `http://localhost:3001`
- Langfuse (traces): `http://localhost:3000` (admin@example.com / admin1234)

## Wiring

- Backend/worker conectam nos serviços pelos nomes do compose (rede interna):
  `DATABASE_URL`, `REDIS_URL`, `CELERY_*` → `postgres`/`redis`;
  `OTEL_EXPORTER_OTLP_ENDPOINT` e `LANGFUSE_HOST` → `langfuse`.
- O frontend usa `NEXT_PUBLIC_API_URL=http://localhost:8000` (chamadas diretas
  do browser) e `BACKEND_INTERNAL_URL=http://backend:8000` (rewrite
  `/api/backend/*` server-side); `NEXTAUTH_URL=http://localhost:3001`.
- **Ollama externo**: containers alcançam o host via `host.docker.internal`
  (`extra_hosts: host-gateway`); `LLM_BASE_URL=${LLM_BASE_URL:-http://host.docker.internal:11434}`.
- Credenciais de infra (postgres, minio, clickhouse) são dev-only com default
  via interpolação `${VAR:-default}` e podem ser sobrescritas no `.env`; os
  segredos do app (`JWT_SECRET`, `GITHUB_TOKEN`, `NEXTAUTH_SECRET`) vêm do
  `.env` — nada de token/secret hardcoded no compose.

## Critérios de aceite (AC)

- AC-001 — compose com os 9 serviços e sem `ollama`.
- AC-002 — portas 5433/6379/3000/8000/3001 mapeadas corretamente.
- AC-003 — backend e worker usam a mesma imagem (`Dockerfile` raiz); frontend usa `frontend/Dockerfile`.
- AC-004 — `depends_on` + healthcheck em todos os serviços.
- AC-005 — sem credencial hardcoded; segredos via interpolação.
- AC-006 — `.env.example` documenta as variáveis do compose.
- AC-007 — teste de estrutura roda via `pytest` sem Docker.
- AC-008 — wiring de env aponta para os nomes dos serviços.
- AC-009 — esta documentação + README cobrem subida/endpoints/Ollama.
