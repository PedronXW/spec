# F-059 — Pipeline sem DB nos nodes

## O que foi feito

### AC-001 — `pipeline_data`
`app/services/pipeline_data.py` centraliza:
- `project_info(project_id)`
- `load_knowledge(project_id, company_id, demand_type)`
- `review_types(company_id, kind, knowledge)`
- `update_status(demand_id, status, **fields)`

Tudo via `UnitOfWork`.

### AC-002 — Nodes sem DB
`classify`, `knowledge`, `implement`, `pr`, `review_battery` e `verify` não
importam mais `SessionLocal`, `app.db` nem repositórios. `pipeline/persistence.py`
delega para `pipeline_data.update_status`.

### AC-003 — Baseline
O `.architecture-baseline.txt` não possui mais `node_no_persistence`; restam as
dívidas de LLM/sandbox/git para a spec de LLM.

### AC-004 — Suíte
Testes de classify/knowledge/review/implement/verify/pipeline continuam verdes.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Validação

```bash
python -m pytest tests/test_pipeline_service_context.py tests/test_langgraph_classify_knowledge.py -q
python scripts/architecture_check.py
```
