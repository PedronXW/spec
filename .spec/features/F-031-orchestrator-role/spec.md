# F-031 — Orquestrador v1

## Histórias de usuário
- <U-001> **Como** plataforma, **quero** compor Oráculo→Morpheus→Smith→Neo, **para** executar uma entrega com gates.
- <U-002> **Como** segurança, **quero** bloquear a aplicação quando Smith reprova, **para** não materializar mudanças inválidas.

## Critérios de aceite
- AC-001 — [U-001] `run_delivery` gera ExpectationPack/PlanDAG, revisa artefatos e aplica quando aprovado.
- AC-002 — [U-002] Veredito `changes_required` bloqueia a aplicação (nenhum arquivo escrito).
- AC-003 — [U-001] Sem implementação gera `OrchestratorError`; plano cobre os ACs.

## Suposições
- A-001 — Entrada: PipelineState com implementation/spec/target_files. — confirmada
- A-002 — LLC opcional via gateway; sem gateway usa determinístico. — confirmada
- A-003 — Neo aplica em raiz local; sandbox/verify ficam fora desta spec. — confirmada
