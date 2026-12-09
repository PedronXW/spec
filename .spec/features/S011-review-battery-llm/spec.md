# S011 — Review battery (LLM)

## Histórias de usuário
- U-001 — **Como** um member, **quero** que, após `verified`/`pr_ready`, a esteira execute a **bateria de revisões automáticas** (`review_battery`) usando os `ReviewType` configurados (S010), **para** validar a mudança antes da revisão humana.
- U-002 — **Como** um dev, **quero** que cada ReviewType seja executado via LLM sobre o diff/contexto da demanda, produzindo **findings** com severidade, e que a bateria consolide um **veredito** (APROVADO / MUDANÇAS NECESSÁRIAS), **para** decidir se a mudança segue.
- U-003 — **Como** um member, **quero** ver os resultados da bateria por tipo (findings, veredito) na demanda, **para** rastreabilidade.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] Nó `review_battery` (após `pr_ready`) carrega os ReviewTypes ativos e executa cada um via LLM (structured output: `ReviewFinding {severity, file, issue, suggestion}`), persistindo `review_results` (por tipo) na demanda.
- AC-002 — [U-002] Consolidação: se algum ReviewType tem finding de severidade bloqueante (∈ `blocking_severities`), veredito = `changes_required`; senão `approved`.
- AC-003 — [U-002] Demanda avança para `reviewed` (veredito approved) ou `review_failed` (changes_required); `status_history` registra.
- AC-004 — [U-003] `GET /demands/{id}` expõe `review_results` (por tipo: findings + verdict).

## Suposições
- A-001 — ReviewTypes ativos = `enabled=true` (todos os seedados na v1; seleção por projeto em fases futuras). — confirmada
- A-002 — `review_battery` usa o diff/contexto (implementation + tests) como entrada do LLM; LLM fake nos testes. — confirmada
- A-003 — Severidade bloqueante default por tipo vem de `blocking_severities` do ReviewType (S010). — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: `review_failed` não-terminal; auto-fix/retry em fases futuras. — confirmada