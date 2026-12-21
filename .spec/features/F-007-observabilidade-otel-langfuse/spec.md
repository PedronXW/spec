# F-007 — Observabilidade OTel → Langfuse

## Histórias de usuário
- U-001 — **Como** operador/dev, **quero** que a esteira e as chamadas de LLM sejam rastreadas no Langfuse (prompt, modelo, latência, árvore de spans), **para** monitorar os processos de IA de ponta a ponta.
- U-002 — **Como** operador, **quero** que a stack Docker Compose entregue os traces ao Langfuse (endpoint OTLP correto e buckets MinIO), **para** que o tracing funcione de fato no ambiente local.

## Critérios de aceite
> Critérios são registrados mecanicamente (AC-### → story → semântica técnica → dono T-###)
> — edite `criteria.reg` e reflita aqui por legibilidade ponto a ponto.

- AC-001 — [U-001] `setup_telemetry` configura o `TracerProvider` global via SDK do Langfuse quando há chaves, exporta todos os spans (`should_export_span`) e é idempotente.
- AC-002 — [U-001] Sem chaves do Langfuse há fallback para exporter OTLP HTTP (normalizando `/v1/traces`); com `TELEMETRY_ENABLED=false` o setup é no-op.
- AC-003 — [U-001] `LLMService` anexa o `CallbackHandler` do Langfuse às invocações quando telemetria e chaves estão ativas; sem chaves/telemetria desligada não anexa.
- AC-004 — [U-001] A app FastAPI chama `setup_telemetry(app)`; o worker Celery inicializa no `worker_process_init` (após o fork) e encerra no `worker_process_shutdown`.
- AC-005 — [U-002] Backend/worker usam `OTEL_EXPORTER_OTLP_ENDPOINT=http://langfuse:3000/api/public/otel` e `LANGFUSE_HOST`; o serviço `langfuse` depende de `minio-init`.
- AC-006 — [U-002] O serviço `minio-init` cria os buckets `langfuse-events` e `langfuse-media` no MinIO.
- AC-007 — [U-002] `.env.example` documenta `TELEMETRY_ENABLED`, `LANGFUSE_INIT_ORG_ID`/projeto e senha inicial com pelo menos 8 caracteres.
- AC-008 — [U-001] A dependência `greenlet` está declarada em `pyproject.toml` (necessária à instrumentação do SQLAlchemy).

## Suposições (status: aberto|confirmada|rejeitada)
- A-001 — Langfuse v4 roda em modo `events_only`: a leitura se dá pela UI/eventos (`/api/public/v2/observations`), e `/api/public/traces` responde 404 por design. — confirmada
- A-002 — O SDK Langfuse v5 cria o `TracerProvider` global e exporta via OTLP para `LANGFUSE_HOST`; `should_export_span=True` inclui também spans da aplicação. — confirmada
- A-003 — O Langfuse v4 não cria os buckets MinIO; `minio-init` usa `amazon/aws-cli` para `s3 mb`. — confirmada
- A-004 — As credenciais `admin@example.com`/`admin1234` são apenas inicialização de dev (produção usa secrets). — confirmada
- A-005 — O Celery roda em pool prefork: a telemetria inicializa no `worker_process_init` (filho, após o fork) e encerra no `worker_process_shutdown`. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: o endpoint OTLP correto é `http://langfuse:3000/api/public/otel` (a porta 4318 não é exposta pelo Langfuse v4). — confirmada
