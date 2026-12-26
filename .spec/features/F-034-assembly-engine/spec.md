# F-034 — Assembleia engine

## Histórias de usuário
- <U-001> **Como** plataforma, **quero** agregar votos dos papéis, **para** aprovar entregas com quórum e maioria.
- <U-002> **Como** segurança, **quero** que achados graves bloqueiem, **para** não aprovar com ressalva crítica.

## Critérios de aceite
- AC-001 — [U-001] Quórum ≥3 + maioria aprovada e sem achado grave → `approved_for_dev_review`.
- AC-002 — [U-002] Qualquer `critical/high` bloqueia, mesmo com maioria → `changes_required` + CorrectionList.
- AC-003 — [U-001] Sem quórum/empate → `needs_human_decision`, preservando achados.
- AC-004 — [U-002] CorrectionList derivada com owner/target/severity/acceptance_check.

## Suposições
- A-001 — Votantes: oracle/morpheus/architect/smith/merovingian. — confirmada
- A-002 — Blocking severities: critical/high. — confirmada
- A-003 — Sem debate LLM nesta spec; agregação determinística. — confirmada
