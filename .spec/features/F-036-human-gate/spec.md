# F-036 — Decisão humana da assembleia

## Histórias de usuário
- <U-001> **Como** humano, **quero** aprovar/rejeitar ou autorizar mais ciclos, **para** decidir quando a automação não converge.
- <U-002> **Como** segurança, **quero** decisões explícitas e erros claros, **para** evitar estados inválidos.

## Critérios de aceite
- AC-001 — [U-001] `approve` leva a `approved_for_dev_review` (override humano).
- AC-002 — [U-001] `reject` leva a `changes_required`.
- AC-003 — [U-001] `extra_cycles` marca `extra_cycles=True` e status `changes_required`.
- AC-004 — [U-002] Decisão inválida gera `HumanGateError`.

## Suposições
- A-001 — Entrada: AssemblyVerdict; sem persistência nesta spec. — confirmada
- A-002 — Decisões: approve/reject/extra_cycles. — confirmada
- A-003 — Aprovação humana não faz merge automático (só libera para dev review). — confirmada
