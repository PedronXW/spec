# S004 — Demandas + disparo Celery

Feature que cria demandas vinculadas a projetos, dispara o desenvolvimento via
Celery e expõe consulta de status. A esteira LangGraph completa é a S005 — aqui
a task Celery é um stub que avança a demanda (`created → queued → classified`)
e conclui o job.

## Critérios de aceite implementados

- **AC-001** — `POST /demands` cria demanda persistida (status `created`) vinculada a um projeto da company; member com acesso ao projeto pode criar. _(dono: T-DEMAND)_
- **AC-002** — `POST /demands/{id}/start` cria um `Job` (`queued`) e enfileira a task Celery; **criação não dispara nada**. _(dono: T-JOB)_
- **AC-003** — A task Celery (modo **eager** nos testes) atualiza o status da demanda (`queued` → `classified`) e conclui o job. _(dono: T-JOB)_
- **AC-004** — `GET /demands/{id}` retorna a demanda com status e job mais recente. _(dono: T-DEMAND)_
- **AC-005** — `GET /demands?project_id=` lista as demandas de um projeto da company. _(dono: T-DEMAND)_
- **AC-006** — Member da Company A recebe `404` ao acessar demanda de outra company. _(dono: T-MULTI)_

## Notas técnicas

- **Modelos**: `Demand` (company_id, project_id, title, description, status) e
  `Job` (demand_id, status `queued|running|completed|failed`, error).
- **Enums**: `DemandStatus` (todos os estados da esteira) e `JobStatus`.
- **Celery**: `app/jobs/celery_app.py` (broker/backend do settings) +
  `app/jobs/tasks.py` (`start_demand_task`, stub da esteira). Em runtime usa
  Redis; em testes `task_always_eager=True` (execução síncrona).
- **Disparo**: `start_demand` cria o job, commit, depois `start_demand_task.delay(...)`.
- **RBAC**: member precisa de membership no projeto para criar/disparar demandas
  (`_require_project_access`); owner/admin da company também podem; projeto de
  outra company → `404`.
- Estrutura C-S-R: rotas em `app/api/routes/demands.py`, services em
  `app/services/demand.py`, repos em `app/repositories/demand.py`.

## Ajustes do deep review (F4)

- **RBAC em leitura (high)**: `get_demand`/`list_demands` agora exigem acesso ao
  projeto (`_require_project_access`), consistente com create/start; rota
  `get_one` captura `PermissionDenied` (antes → 500).
- **Enums de status**: `DemandStatus`/`JobStatus` agora usados nos models, repos,
  services e schemas (antes literais soltos).
- **Task com error handling**: `start_demand_task` marca o job como `failed` com
  erro em caso de exceção (antes podia deixar `running`/`queued` pendurados).
- **`start_demand` idempotente**: rejeita disparo de demanda em estado terminal
  (`approved`/`rejected`) e retorna o status real do job (não hardcoded).
- **Helper de erro compartilhado**: `app/api/routes/errors.py` (`raise_rbac_error`)
  usado em projects.py e demands.py (removida duplicação).
- **Índices**: `index=True` em `Demand.company_id/project_id` e `Job.demand_id`;
  tiebreaker `Job.id.desc()` em `get_latest`.
- **`Demand.company`** com `back_populates="demands"` (consistente).
- **Testes fortalecidos**: member com membership pode criar (200), member de
  outro projeto → 403, start inexistente → 404, título em branco → 422,
  persistência do Job no DB, eager determinístico (`classified` + `completed`).

## Verificação

- `pytest tests/` → 38 testes passando (11 novos + 27 de S001–S003).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S004-demands-celery` → todos os ACs PASS.

Próximas features: S005 (esteira LangGraph classify/knowledge), S006 (análise + ACs).