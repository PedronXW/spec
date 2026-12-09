# S005 — Esteira LangGraph (classify/knowledge)

## Histórias de usuário
- U-001 — **Como** um member, **quero** que, ao disparar uma demanda (`start`), a task Celery rode o grafo LangGraph da esteira (em vez do stub da S004), **para** que a demanda avance pelos estados reais.
- U-002 — **Como** um member, **quero** que o nó `classify` determine **setor, projeto e tipo** (`dev|ml|data_engineering`) da demanda usando LLM com output estruturado (Pydantic), **para** que a esteira saiba qual projeto/regras aplicar.
- U-003 — **Como** um member, **quero** que o nó `knowledge` injete o **conhecimento do projeto** (índice do scan + `process_spec` + regras do tipo) no contexto da esteira, **para** que as fases seguintes (S006+) tenham o contexto necessário.
- U-004 — **Como** um dev, **quero** que a esteira seja instrumentada (OpenTelemetry → Langfuse) e use **checkpointer no Postgres**, **para** rastrear e retomar a execução.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] A task Celery `start_demand_task` invoca `PipelineService.run(demand_id)` que executa o grafo LangGraph (não mais o stub); a demanda avança de `queued` para pelo menos `knowledge_ready`.
- AC-002 — [U-002] O nó `classify` produz `setor`, `projeto` e `tipo` via LLM com output estruturado (Pydantic), persistidos na demanda; com LLM indisponível, usa fallback determinístico (tipo default da demanda).
- AC-003 — [U-003] O nó `knowledge` carrega o índice do scan do projeto (se houver) + `process_spec` + regras do tipo (ex. `requires_product_design_review`), e registra isso no estado do grafo.
- AC-004 — [U-004] O grafo usa checkpointer (Postgres via SQLAlchemy) e é instrumentado com OTel (tracer ativo; span por nó quando um tracer está configurado).
- AC-005 — [U-001] Estados do grafo são persistidos no `Demand.status` a cada transição (ex. `queued → classified → knowledge_ready`).

## Suposições
- A-001 — LLM agnóstico (LangChain, default Ollama `qwen2.5-coder`); em testes, LLM é **mockado/fake** (sem Ollama obrigatório) e o fallback cobre ausência. — confirmada
- A-002 — `PipelineService` é o orquestrador; os nós chamam services/repos (C-S-R), nunca DB direto na rota. — confirmada
- A-003 — O grafo nesta spec cobre apenas `classify` e `knowledge`; os demais nós (analyze/test_author/implement/...) são S006+. — confirmada
- A-004 — Checkpointer do LangGraph usa a mesma engine SQLAlchemy (tabela `checkpoint`); tracing OTel é best-effort (sem tracer configurado, não falha). — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: `setor` é livre (string curta do LLM); `projeto` resolve contra os projetos da company do demand. — confirmada