# F-052 — Self-host e real gate checks

## Histórias de usuário
- <U-001> **Como** operador, **quero** checklist de self-host, **para** validar ambiente antes de subir.
- <U-002> **Como** mantenedor, **quero** um gate de credenciais reais, **para** bloquear o "v1 pronto" sem integrações.

## Critérios de aceite
- AC-001 — [U-002] `real_gate` lista credenciais ausentes e sai 1; com todas presentes sai 0.
- AC-002 — [U-001] `selfhost_check` valida segredos/URLs sem placeholders e docs de self-host.
- AC-003 — [U-001] `docs/self-host.md` descreve requisitos e execução via compose.

## Suposições
- A-001 — Gate de credenciais reais é o F-058 operacional. — confirmada
- A-002 — Checks são scripts stdlib, sem rede. — confirmada
- A-003 — Placeholders conhecidos (`change-me`, localhost) falham. — confirmada
