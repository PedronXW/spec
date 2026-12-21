# F-007 — Observabilidade OTel → Langfuse

## Contexto
O Langfuse estava na stack, mas **nenhum trace chegava**: o tracer era no-op, o
endpoint OTLP apontava para uma porta fechada, os buckets do MinIO não existiam e
as chamadas de LLM não tinham callback. Esta feature liga a observabilidade de
ponta a ponta.

## O que foi feito

### Tracing (AC-001, AC-002, AC-003, AC-004, AC-008)
- `app/integrations/telemetry.py`: `setup_telemetry()` idempotente. Com chaves do
  Langfuse, cria o `TracerProvider` global via SDK (exportando **todos** os spans,
  inclusive os da aplicação); sem chaves cai para `OTLPSpanExporter` HTTP
  normalizando `/v1/traces` (com Basic auth quando há chaves). `TELEMETRY_ENABLED=false`
  é no-op. Instrumenta FastAPI, SQLAlchemy, HTTPX e Celery.
- `app/main.py` chama `setup_telemetry(app)` e faz flush no shutdown do lifespan; `app/jobs/celery_app.py` inicializa a
  telemetria no `worker_process_init` (após o fork do pool prefork) e finaliza no
  `worker_process_shutdown`, evitando threads herdadas.
- `app/integrations/llm.py`: anexa `langfuse.langchain.CallbackHandler` às
  invocações do LLM quando telemetria + chaves estão ativas, gravando geração
  (prompt, modelo, latência) na árvore do trace.
- `pyproject.toml`: declara `greenlet` (exigido pela instrumentação SQLAlchemy) e
  fixa `langfuse>=5.0` (APIs `should_export_span`/`langfuse.langchain`).
- `tests/test_telemetry.py` cobre cada critério AC-001..AC-008.

### Compose / persistência (AC-005, AC-006, AC-007)
- `docker-compose.yaml`: backend/worker com
  `OTEL_EXPORTER_OTLP_ENDPOINT=http://langfuse:3000/api/public/otel` e
  `LANGFUSE_HOST`; serviço `minio-init` (amazon/aws-cli) cria os buckets
  `langfuse-events` e `langfuse-media`; `langfuse` passa a depender dele.
- `.env.example`: documenta `TELEMETRY_ENABLED`, `LANGFUSE_INIT_ORG_ID`/projeto e
  senha inicial com ≥ 8 caracteres.

## Verificação manual
- Em Langfuse v4 `events_only`, os eventos recebem spans `GET /health` e
  `verify-llm-ai-monitoring` → `RunnableSequence` → `ChatOllama` (**GENERATION**,
  modelo configurado em `LLM_MODEL`, input capturado). `/api/public/traces`
  responde 404 por design; os dados são lidos pela UI e por
  `/api/public/v2/observations` (ver A-001). A verificação manual usou `llama3.2`
  no `.env` local; o default do projeto é `qwen2.5-coder`.

## Critérios
- AC-001, AC-002, AC-003, AC-004, AC-008 — tracing e instrumentação.
- AC-005, AC-006, AC-007 — entrega e persistência no compose.

## Notas de upgrade
- `langfuse>=5.0` é obrigatório (APIs `should_export_span` e `langfuse.langchain`).
- O `TELEMETRY_ENABLED` é opt-in (default `false`); o compose liga explicitamente.
- Em volumes Langfuse já existentes, `LANGFUSE_INIT_*` (org/usuário/projeto/chaves)
  **não** roda de novo: use as chaves já existentes no projeto ou recrie o volume
  (`docker compose down -v`) para um init limpo. O mesmo vale para a senha inicial.
- `minio-init` é uma extensão da F-001: cria os buckets exigidos pelo Langfuse v4
  antes de `langfuse`/`langfuse-worker` subirem.
