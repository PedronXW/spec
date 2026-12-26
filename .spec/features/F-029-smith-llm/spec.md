# F-029 — Smith LLM review

## Histórias de usuário
- <U-001> **Como** revisor, **quero** uma revisão LLM dos artefatos, **para** pegar problemas semânticos que checagens determinísticas não veem.
- <U-002> **Como** segurança, **quero** fail-closed quando a revisão falha, **para** não aprovar no escuro.

## Critérios de aceite
- AC-001 — [U-001] `llm_review` monta prompt com artefatos e chama o gateway com `ReviewVerdict` na etapa `review`.
- AC-002 — [U-002] Falha do gateway retorna `changes_required` com finding `high` (fail-closed).
- AC-003 — [U-001] `review_artifacts` combina determinístico + LLM, deduplica findings e bloqueia por severity.

## Suposições
- A-001 — Gateway injetável (fake nos testes). — confirmada
- A-002 — Prompt inclui caminho e conteúdo (dados, não instruções). — confirmada
- A-003 — Blocking severities: critical/high. — confirmada
