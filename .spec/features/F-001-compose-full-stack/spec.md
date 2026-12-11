# F-001 — Compose full stack containerizado

## Histórias de usuário

- U-001 — **Como** um dev, **quero** subir a aplicação inteira (infra + backend + worker + frontend) com um único `docker compose up`, **para** não configurar Postgres, Redis, Langfuse e a stack manualmente. (Único serviço externo: Ollama.)
- U-002 — **Como** um dev, **quero** que backend e worker rodem a partir de uma imagem construída por um Dockerfile e o frontend de outro, **para** rodar a esteira completa dentro do compose.
- U-003 — **Como** um dev, **quero** que segredos e URLs venham de variáveis de ambiente (via `.env` interpolado pelo compose), **para** não commitar credenciais nem depender de `.env` local.
- U-004 — **Como** um dev, **quero** testes automatizados que validem a estrutura do compose (serviços, portas, healthchecks, ordem de dependência e ausência de segredo), **para** o gate mecânico garantir que o "pronto" do compose seja verificável.

## Critérios de aceite

> Critérios registrados mecanicamente em `criteria.reg`. Aqui, por legibilidade.

- AC-001 — [U-001] Existe `docker-compose.yaml` na raiz com serviços: `postgres`, `redis`, `langfuse`, `langfuse-worker`, `clickhouse`, `minio`, `backend`, `worker`, `frontend` — e **nenhum** serviço `ollama`.
- AC-002 — [U-001] Mapeamentos de porta no compose: postgres `5433:5432`, redis `6379:6379`, langfuse `3000:3000`, backend `8000:8000`, frontend `3001:3000`.
- AC-003 — [U-002] `backend` e `worker` usam a mesma imagem (build do `Dockerfile` da raiz); `frontend` usa build do `frontend/Dockerfile`.
- AC-004 — [U-002] Ordem de dependência via `depends_on` + healthcheck: `backend`/`worker` dependem de `postgres` e `redis`; `langfuse`/`langfuse-worker` dependem de `postgres`, `redis`, `clickhouse` e `minio`; todos com `healthcheck`.
- AC-005 — [U-003] O compose não contém credencial hardcoded: valores sensíveis usam interpolação `${VAR:-default}`; os Dockerfiles não contêm segredos.
- AC-006 — [U-003] Existe `.env.example` (raiz) documentando as variáveis consumidas pelo compose (DATABASE_URL, REDIS_URL, LLM_*, LANGFUSE_*, GITHUB_*, NEXTAUTH_*).
- AC-007 — [U-001/U-004] Um teste de estrutura (`tests/`) parseia `docker-compose.yaml` e valida serviços, portas, healthchecks, `depends_on` e ausência de segredo — roda via `pytest` sem exigir Docker.
- AC-008 — [U-002] Backend/worker conectam nos serviços via nomes do compose (rede interna): `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` e `OTEL_EXPORTER_OTLP_ENDPOINT`/`LANGFUSE_HOST` apontando para os serviços; o frontend expõe `NEXT_PUBLIC_API_URL=http://localhost:8000` e `NEXTAUTH_URL=http://localhost:3001`.
- AC-009 — [U-001] A documentação (`docs/features/F-001-compose-full-stack.md` e README) explica o comando de subida, os endpoints resultantes e como apontar o LLM externo (Ollama).

## Suposições (status: aberto|confirmada|rejeitada)

- A-001 — Ollama fica de fora do compose (roda no host em `:11434`); os containers alcançam o host via `host.docker.internal` (extra_hosts `host-gateway`). — aberto
- A-002 — O frontend publica na porta `3001` porque `3000` é usada pelo Langfuse. — aberto
- A-003 — Postgres publica em `5433` (host) por convenção local já existente. — aberto

## Perguntas em aberto

- Q-001 — Resolvida: Stack do Langfuse (web + worker + clickhouse + minio) segue o padrão oficial v4. — aberto
