# S004 — Demandas + disparo Celery

## Histórias de usuário
- U-001 — **Como** um member da company com acesso ao projeto, **quero** criar uma demanda (título, descrição, projeto, tipo) vinculada ao projeto, **para** que ela entre na esteira de desenvolvimento.
- U-002 — **Como** um member, **quero** **disparar o início do desenvolvimento** de uma demanda, **para** que um job Celery seja enfileirado e a esteira rode em background (o `start` é quem dispara; criação não roda nada).
- U-003 — **Como** um member, **quero** consultar o status de uma demanda (e seu job), **para** acompanhar o progresso da esteira (`created → queued → ... → approved|rejected`).
- U-004 — **Como** um member da Company A, **quero** não enxergar demandas de outra company, **para** manter o isolamento multi-tenancy.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] `POST /demands` cria uma demanda persistida vinculada a um projeto da company (member com acesso ao projeto); status inicial `created`.
- AC-002 — [U-002] `POST /demands/{id}/start` cria um `Job` (status `queued`) e enfileira uma task Celery; a criação em si não enfileira nada.
- AC-003 — [U-002] A task Celery executada atualiza o status da demanda para `queued` e depois para um estado de esteira (`classified`/etc.) — verificado com **modo eager** do Celery (execução síncrona no teste).
- AC-004 — [U-003] `GET /demands/{id}` retorna a demanda com status e job mais recente.
- AC-005 — [U-003] `GET /demands?project_id=` lista as demandas de um projeto da company.
- AC-006 — [U-004] Member da Company A recebe `404` ao acessar demanda de outra company.

## Suposições
- A-001 — Celery roda com broker Redis; em testes usa **`task_always_eager=True`** (execução síncrona, sem Redis). — confirmada
- A-002 — S004 cria a estrutura de demanda/job/fila; **a esteira LangGraph completa é a S005** — aqui a task Celery executa um stub que avança a demanda para `queued` e registra o job como `running`/`completed`. — confirmada
- A-003 — Job guarda estado (`queued|running|completed|failed`) e referência à demanda. — confirmada
- A-004 — Apenas member com membership no projeto cria/dispara demandas daquele projeto; owner/admin da company também podem (owner/admin de projeto). — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: member sem acesso ao projeto → `403`; projeto de outra company → `404`. — confirmada