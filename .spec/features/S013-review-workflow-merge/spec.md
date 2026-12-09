# S013 — Review workflow + UI + merge configurável

## Histórias de usuário
- U-001 — **Como** um member/reviewer, **quero** **iniciar a revisão** de uma demanda `reviewed`, **para** que ela entre em `in_review` e o ambiente de preview (S012) fique disponível.
- U-002 — **Como** um reviewer, **quero** **aprovar** ou **rejeitar** uma demanda em revisão, **para** concluir o ciclo (merge do PR ou feedback).
- U-003 — **Como** um dev, **quero** que o merge do PR siga a política do projeto (`merge_policy`: `auto` ou `manual`), **para** controlar quando o merge acontece.
- U-004 — **Como** um member, **quero** ver o estado da revisão (in_review, aprovada, rejeitada) e o veredito da bateria (S011) na demanda, **para** acompanhar.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] `POST /demands/{id}/review/start` (member com acesso) inicia a revisão → demanda `in_review` (e auto-inicia o preview se não estiver rodando).
- AC-002 — [U-002] `POST /demands/{id}/review/approve` (member) aprova → demanda `approved`; se `merge_policy=auto`, invoca o merge do PR (via provider git); se `manual`, apenas sinaliza.
- AC-003 — [U-002] `POST /demands/{id}/review/reject` com feedback → demanda `rejected` (não-terminal).
- AC-004 — [U-003] `ProjectConfig.merge_policy` (`auto`/`manual`) lido no approve para decidir merge.
- AC-005 — [U-004] `GET /demands/{id}` expõe `review` (status, verdict, merge_result) — estado final.

## Suposições
- A-001 — Só demanda `reviewed` inicia revisão; só `in_review` aprova/rejeita (validação de transição). — confirmada
- A-002 — Merge `auto` usa `GitProvider` para merge do PR; em testes `LocalGitProvider` simula merge (marca merge_result). — confirmada
- A-003 — `rejected` não-terminal; re-análise/retry em fases futuras. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: UI (review de produto/design via Langfuse + dev via código) é exposta via API/JSON nesta spec; UI web completa fica para versões futuras. — confirmada