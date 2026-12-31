# F-059 — Pipeline sem DB nos nodes

## Contexto

Os nós do LangGraph abriam `SessionLocal` e usavam repositórios diretamente.
A regra é que nodes chamem services; só services/repositórios falam com o banco.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** nodes sem DB, **para** testá-los e
  trocar persistência sem tocar no grafo.
- <U-002> **Como** mantenedor, **quero** dados do pipeline via service, **para**
  centralizar config/knowledge/status.

## Critérios de aceite

- AC-001 — [U-002] `services/pipeline_data.py` fornece `project_info`,
  `load_knowledge`, `review_types` e `update_status` usando `UnitOfWork`.
- AC-002 — [U-001] Nós do pipeline não importam `SessionLocal`, `app.db` nem
  repositórios; `pipeline/persistence.py` delega ao service.
- AC-003 — [U-001] O baseline não tem mais entradas `node_no_persistence`.
- AC-004 — [U-002] Testes de classify/knowledge/review/implement/verify passam.
- AC-005 — [U-002] `docs/features/F-059-pipeline-service-context.md` cita os ACs.

## Suposições

- A-001 — LLM/sandbox/git dos nodes permanecem como dívida para a spec de LLM. — confirmada
- A-002 — Contratos do grafo/estado não mudam. — confirmada
