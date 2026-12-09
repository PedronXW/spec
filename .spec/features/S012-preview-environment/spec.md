# S012 — Preview environment

## Histórias de usuário
- U-001 — **Como** um member, **quero** que, ao iniciar a revisão de uma demanda `pr_ready`, seja criado um **ambiente de preview** do app a partir do branch/PR, **para** que produto/design validem a funcionalidade.
- U-002 — **Como** um dev, **quero** que o preview seja protegido por **URL + token** (basic-auth) gerado por demanda, **para** que só o time de revisão acesse.
- U-003 — **Como** um member, **quero** ver a URL/token/status do preview na demanda e poder **destruir** o preview ao aprovar/rejeitar.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] `app/preview/` define `PreviewProvider` (ABC: `start`, `stop`, `status`) e `LocalPreviewProvider` (v1: expõe URL simulada + token; não sobe Docker de verdade).
- AC-002 — [U-001] `POST /demands/{id}/preview/start` (member com acesso) inicia o preview, gera token, persiste `preview {url, token, status}` na demanda.
- AC-003 — [U-002] URL do preview contém um token de acesso por demanda.
- AC-004 — [U-003] `GET /demands/{id}` expõe `preview` (url/token/status).
- AC-005 — [U-001/3] `POST /demands/{id}/preview/stop` encerra o preview (status `stopped`).
- AC-006 — [U-001] Iniciar preview de demanda não-`pr_ready` → erro (400/409).

## Suposições
- A-001 — `LocalPreviewProvider` v1 não sobe Docker real; gera uma URL simulada (`local://preview/<demand_id>`) + token (UUID) e status `running`. Docker real fica para evolução. — confirmada
- A-002 — `preview` é inicializado no `start` (não no fim do pipeline); revisão humana de produto/design usa essa URL. — confirmada
- A-003 — Acesso ao preview via API exige member com acesso ao projeto (RBAC existente). — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: preview fica em `running` até `stop`; `stop` marca `stopped` (sem teardown real na v1 local). — confirmada