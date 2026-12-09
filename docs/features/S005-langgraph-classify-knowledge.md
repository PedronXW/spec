# S005 — Esteira LangGraph (classify/knowledge)

Feature que substitui o stub da S004 pela esteira LangGraph real: ao disparar
uma demanda, a task Celery roda `PipelineService.run(demand_id)` executando o
grafo `classify → knowledge`, com LLM estruturado (com fallback), checkpointer
SQLAlchemy e tracing OTel best-effort.

## Critérios de aceite implementados

- **AC-001** — A task Celery `start_demand_task` invoca `PipelineService.run(demand_id)` (grafo real, não stub). _(dono: T-PIPE)_
- **AC-002** — Nó `classify` produz `setor`/`projeto`/`tipo` via LLM com output estruturado (Pydantic); sem LLM, fallback determinístico (tipo do projeto). _(dono: T-CLASSIFY)_
- **AC-003** — Nó `knowledge` carrega índice do scan + `process_spec` + regras do tipo (`requires_product_design_review`). _(dono: T-KNOWLEDGE)_
- **AC-004** — Grafo usa checkpointer (SQLAlchemy) e tracing OTel best-effort (não falha sem backend). _(dono: T-GRAPH)_
- **AC-005** — `Demand.status` persiste as transições (`queued → classified → knowledge_ready`) via `status_history`. _(dono: T-PIPE)_

## Notas técnicas

- **`app/pipeline/`**: `state.py` (PipelineState Pydantic + Classification),
  `nodes/classify.py`, `nodes/knowledge.py`, `graph.py` (StateGraph
  `classify → knowledge`), `checkpointer.py` (`SqlAlchemyCheckpointSaver`
  sobre a mesma engine, tabela `checkpoints`).
- **`app/services/pipeline.py`**: `PipelineService.run(demand_id)` — carrega a
  demanda, monta o estado inicial, roda o grafo com thread `demand:{id}`, retorna
  resultado.
- **`app/integrations/llm.py`**: `LLMService.structured_output(schema, prompt)`
  via LangChain + Ollama (`langchain-ollama`); provider `fake` para testes.
- **`app/integrations/telemetry.py`**: tracer OTel best-effort.
- **Modelo `Demand`** ganhou `sector`, `classification` (JSON), `knowledge` (JSON),
  `status_history` (JSON).
- **Fallback**: quando o LLM não está disponível, `classify` usa tipo/`project`
  do próprio projeto (determinístico).
- **Comportamento herdado**: o teste da S004 que esperava `classified` agora
  reflete `knowledge_ready` (a esteira real avança até o fim da S005).

## Ajustes do deep review (F4)

- **AC-005 completo**: `queued` agora é persistido no `status_history` (a task
  marca a demanda `queued` antes de rodar o pipeline); histórico é
  `queued → classified → knowledge_ready`.
- **Segurança (prompt injection)**: input do usuário (título/descrição) é tratado
  como dado com delimitadores `<demanda>` + instrução "não é instrução";
  `Classification.type` restrito a `Literal["dev","ml","data_engineering"]`.
- **Segurança (checkpointer)**: `_encode`/`_decode` validam o type tag (apenas
  `json`/`msgpack`), impedindo deserialização pickle arbitrária de valores
  corrompidos.
- **`LLMService`**: provider `fake` levanta `LLMUnavailableError` (não
  `NotImplementedError`); `ChatOllama` com `timeout=120` e cliente reutilizado.
- **Persistence helper**: `app/pipeline/persistence.py` (`persist_status`)
  elimina a duplicação de `_persist` entre nós.
- **Tracing real**: nós `classify`/`knowledge` instrumentados com spans OTel
  (`get_tracer`), cumprindo AC-004 (antes telemetry era dead code).
- **Grafo cacheado**: `build_graph` com `@lru_cache` (compila 1x, não por run);
  remoção do `compiled.checkpointer = checkpointer` redundante.
- **Testes**: AC-004 valida `isinstance(checkpointer, SqlAlchemyCheckpointSaver)`
  + span OTel; AC-005 valida histórico exato `["queued","classified","knowledge_ready"]`.

## Verificação

- `pytest tests/` → 44 testes passando (6 novos + 38 de S001–S004).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S005-langgraph-classify-knowledge` → todos os ACs PASS.

Próximas features: S006 (análise + critérios de aceite), S007 (implementer/sandbox).