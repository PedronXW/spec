# F-027 — Morpheus (PlanDAG)

## Histórias de usuário
- <U-001> **Como** plataforma, **quero** que Morpheus converta a expectativa em um DAG de tarefas, **para** o Neo executar na ordem certa.
- <U-002> **Como** operador, **quero** ferramentas escolhidas pelo tipo de teste, **para** cada AC usar o executor adequado.

## Critérios de aceite
- AC-001 — [U-001] Gera um `PlanNode` por AC, com ferramenta por `test_kind` (structural→inspect, behavioral→implement, e2e→verify) e params do caso.
- AC-002 — [U-001] Dependências de AC são mapeadas para `T-<ac>` (desconhecidas ignoradas); acceptance_checks contém o AC.
- AC-003 — [U-002] Sem AC gera `MorpheusError`; ids são únicos; sem test_plan usa tool=implement.

## Suposições
- A-001 — Entrada: `ExpectationPack` + test_plan (dicts); sem LLM. — confirmada
- A-002 — Node id = `T-<AC-id>`; dependências referenciam ACs existentes. — confirmada
- A-003 — Ferramentas: inspect/implement/verify. — confirmada
