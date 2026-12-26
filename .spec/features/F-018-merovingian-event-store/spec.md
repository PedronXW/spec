# F-018 — Merovingian event store

## Histórias de usuário
- <U-001> **Como** módulo da plataforma, **quero** anexar eventos auditáveis e ordenados, **para** reconstruir o que aconteceu em cada run.
- <U-002> **Como** operador/dev, **quero** consultar e reproduzir eventos por projeto/run/correlação, **para** depurar e auditar entregas.
- <U-003> **Como** revisor, **quero** um evidence pack por run, **para** provar o que foi produzido e verificado.
- <U-004> **Como** segurança, **quero** isolamento por tenant, **para** que uma empresa nunca veja eventos de outra.

## Critérios de aceite
- AC-001 — [U-001] Anexar um `Event` persiste com `company_id`/`project_id`/`run_id` e ordem determinística (seq crescente).
- AC-002 — [U-001] `idempotency_key` evita duplicata: repetir o append retorna o registro existente, sem novo seq.
- AC-003 — [U-002] Listagem filtra por projeto/run/correlação e **isola tenant** (outra empresa não vê os eventos).
- AC-004 — [U-003] Replay devolve eventos em ordem e `EvidencePack` agrega eventos, artefatos, veredito e hashes.
- AC-005 — [U-004] API autenticada: `POST /events`, `GET /projects/{id}/events`, `GET /projects/{id}/runs/{run}/evidence`; acesso cross-tenant é negado.

## Suposições
- A-001 — `Company`/`Project` atuais representam tenant/projeto até a F-019. — confirmada
- A-002 — O input é o contrato `Event` de `app.contracts`; payload é JSON. — confirmada
- A-003 — Ordem por `seq` autoincrement; timestamps em UTC. — confirmada
- A-004 — `idempotency_key` é opcional e única por (company, project). — confirmada
- A-005 — CLI fica para a F-032; esta spec entrega serviço + API. — confirmada

## Perguntas em aberto
- Nenhuma.
