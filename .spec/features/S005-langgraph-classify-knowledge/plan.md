# S005 — Plano

Tarefas (na worktree única da spec):

- T-PIPE — `PipelineService.run(demand_id)` + task Celery chama o pipeline (AC-001, AC-005)
- T-CLASSIFY — nó `classify` (LLM estruturado Pydantic + fallback determinístico) (AC-002)
- T-KNOWLEDGE — nó `knowledge` (índice + process_spec + regras do tipo) (AC-003)
- T-GRAPH — grafo LangGraph com checkpointer SQLAlchemy + tracing OTel best-effort (AC-004)

Dependências: T-GRAPH → T-CLASSIFY → T-KNOWLEDGE → T-PIPE.
Paralelismo: nenhum (sequencial).