# S006 — Análise e critérios de aceite

## Histórias de usuário
- U-001 — **Como** um member, **quero** que, após `knowledge_ready`, a esteira execute o nó `analyze` que define **o que precisa ser feito** (plano) e os **critérios de aceite (ACs)** da demanda, **para** que o desenvolvimento (S007+) tenha alvo verificável.
- U-002 — **Como** um dev, **quero** que os ACs sejam persistidos e acoplados a testes (cada AC ↔ teste), **para** que a verificação seja mecânica (S008).
- U-003 — **Como** um member, **quero** ver os ACs e o plano na demanda (`GET /demands/{id}`), **para** acompanhar o que será desenvolvido.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] O grafo ganha o nó `analyze` (após `knowledge`); ele gera `plano` (o que fazer) e `acceptance_criteria` (lista) via LLM estruturado (Pydantic), com fallback determinístico.
- AC-002 — [U-001/2] Os ACs são persistidos na demanda (`acceptance_criteria` JSON) e cada AC tem `id` único e `description`.
- AC-003 — [U-002] A demanda avança para `analyzed`; `status_history` registra a transição.
- AC-004 — [U-003] `GET /demands/{id}` expõe `plan` e `acceptance_criteria`.

## Suposições
- A-001 — `analyze` recebe do estado o `knowledge` (contexto) para gerar ACs coerentes. — confirmada
- A-002 — AC tem forma `{id, description}`; testes por AC são a S007/S008. — confirmada
- A-003 — Fallback: gera AC genérico a partir do título ("Implementar X → app deve suportar X"). — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: LLM fake nos testes retorna ACs predefinidos. — confirmada